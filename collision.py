import math

CLIP = "materials/tools/toolsplayerclip.vmat"


def mix(a, b, fraction):
    return [x + (y - x) * fraction for x, y in zip(a, b)]


def halfway(rows, index, side):
    """Interpolate halfway on the authored curve, preserving planar ramps exactly."""
    a = rows[index][side]
    b = rows[index + 1][side]
    before = rows[index - 1][side] if index else mix(a, b, -1)
    after = rows[index + 2][side] if index + 2 < len(rows) else mix(a, b, 2)
    return [(-w + 9 * x + 9 * y - z) / 16 for w, x, y, z in zip(before, a, b, after)]


def oblique_exit(midpoint, end, extensions):
    """Carry the staggered shell over the terminal seam with an oblique exit edge."""
    tip = []
    for middle, (x, y, z), extension in zip(midpoint, end, extensions):
        dx, dy = x - middle[0], y - middle[1]
        distance = math.hypot(dx, dy)
        fraction = distance / (distance + extension)
        end_z = middle[2] + (z + 0.5 - middle[2]) / fraction
        tip.append([x + extension * dx / distance, y + extension * dy / distance, end_z])
    return tip


def shell(rows, *, staggered, exit_extensions):
    if staggered:
        midpoints = [[halfway(rows, i, side) for side in range(len(rows[0]))] for i in range(len(rows) - 1)]
        end = oblique_exit(midpoints[-1], rows[-1], exit_extensions) if exit_extensions else rows[-1]
        rows = [rows[0], *midpoints, end]
    # Cross-slope cuts reduce the diagonal crease on twisted panels.
    segments_per_bank = 4
    width = segments_per_bank * (len(rows[0]) - 1) + 1
    row_size = 2 * width
    vertices = []
    for i, profile in enumerate(rows):
        dip = 3 if staggered and i in (0, len(rows) - 1) else 0
        if exit_extensions and i == len(rows) - 1:
            dip = 0
        if staggered and len(rows) == 3:
            dip = 3  # A planar face has no longitudinal seams and needs only one riding plane.
        top = [mix(left, right, column / segments_per_bank)
               for left, right in zip(profile, profile[1:]) for column in range(segments_per_bank)]
        top.append(profile[-1])
        vertices.extend([[round(x, 6), round(y, 6), round(z - dip - depth, 6)]
                         for depth in (0, 2) for x, y, z in top])

    # The winding of each bank depends on which side of the center it occupies.
    a, b, c = (vertices[index] for index in (0, width - 1, row_size))
    reverse = (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0])
    faces = []
    last = (len(rows) - 1) * row_size
    for i in range(width - 1):
        faces.extend(([i + 1, i, i + width, i + width + 1],
                      [last + i, last + i + 1, last + i + width + 1, last + i + width]))
    for row in range(0, last, row_size):
        nxt = row + row_size
        for i in range(width - 1):
            a, b, c, d = row + i, row + i + 1, nxt + i + 1, nxt + i
            faces.extend(([a, b, d], [b, c, d],
                          [a + width, d + width, b + width], [b + width, d + width, c + width]))
        faces.extend(([row, nxt, nxt + width, row + width],
                      [nxt + width - 1, row + width - 1, row + row_size - 1, nxt + row_size - 1]))
    if reverse:
        faces = [face[::-1] for face in faces]
    return {"shape": "mesh", "vertices": vertices, "faces": faces}


def add_shell_pair(operations, name, rows, *, exit_extensions=()):
    for staggered in (False, True):
        operations.append({
            "op": "add_mesh",
            "name": f"course_{name}_{'staggered' if staggered else 'base'}",
            "material": CLIP,
            "options": {"physicsType": "mesh", "bakelighting": False},
            "shape": shell(rows, staggered=staggered, exit_extensions=exit_extensions),
        })
