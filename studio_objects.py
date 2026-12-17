"""Original faceted scenery. Each component is a separate closed solid.

The same meshes go to Blender and to Hammer as decoration (physicsType none).
Local +X faces the viewer. The root is on the ground at the footprint center.
"""
import math


KINDS = ("pine", "spire", "lantern", "tower", "boulder", "house")


def landmark(kind, origin, yaw, size, prefix, aspect=1.0, profile=None):
    """Fit a motif to a reference's proportions while retaining its silhouette."""
    if kind not in KINDS and not (kind=='silhouette' and profile and len(profile)>1):
        raise ValueError(f"Unsupported landmark {kind!r}")
    if (len(origin) != 3 or not all(map(math.isfinite, (*origin, yaw, size, aspect)))
            or min(size, aspect) <= 0):
        raise ValueError("Expected finite placement, positive height and aspect")
    width = size * min(1.75, max(.55, aspect))
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    objects = []

    def world(x, y, z):
        return [origin[0] + width * (x*c - y*s), origin[1] + width * (x*s + y*c),
                origin[2] + size*z]

    def loft(label, role, rings):
        # Ordered loops are counterclockwise looking toward the base.
        n = len(rings[0])
        verts = [world(*p) for ring in rings for p in ring]
        faces = [list(reversed(range(n))), list(range(len(verts)-n, len(verts)))]
        for start in range(0, len(verts)-n, n):
            for i in range(n):
                a, b = start+i, start+(i+1)%n
                faces.append([a, b, b+n, a+n])
        objects.append(dict(ref=f"{prefix}_{label}", role=role,
                            shape=dict(shape="mesh", vertices=verts, faces=faces)))

    def lathe(label, role, profile, n=8, phase=0., outline=None):
        # Each level is (height, radius[, x offset, y offset]). Parallel edges
        # between rings keep even leaning, uneven profiles planar.
        if outline is None:
            angles = [phase + math.tau*i/n for i in range(n)]
            outline = [(math.cos(a), math.sin(a)) for a in angles]
        rings = []
        for z, radius, *offset in profile:
            dx, dy = offset or (0, 0)
            rings.append([(x*radius+dx, y*radius+dy, z) for x, y in outline])
        loft(label, role, rings)

    def block(label, role, x, y, rx, ry, bottom, top):
        loft(label, role, [[(x+a, y+b, z) for a, b in
                            ((-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry))]
                           for z in (bottom, top)])

    if kind == 'silhouette':
        lathe('cutout','foliage',[(i/(len(profile)-1),max(.01,radius),0,offset)
                                  for i,(offset,radius) in enumerate(profile)],12)
    elif kind == "pine":
        lathe("bark", "structure", [(0, .051), (.1, .032), (.87, .012)], 7)
        for i, (base, radius, tip) in enumerate([
                (.16, .25, .56), (.33, .22, .72), (.51, .18, .86), (.68, .13, 1)]):
            angle = 1.6*i
            lathe(f"boughs{i}", "foliage", [
                (base, radius*.56), (base+.024, radius),
                (base+.1, radius*.76), (tip, .006, .018*math.cos(angle), .018*math.sin(angle))
            ], 9, angle)
    elif kind == "boulder":
        outline = [(-.86, -.55), (-.16, -.84), (.59, -.77), (.98, -.24),
                   (.67, .59), (.14, .8), (-.68, .65), (-1., .12)]
        lathe("outcrop", "ground", [(0, .88), (.34, 1), (.72, .78, -.11, .04),
                                   (1, .32, -.32, .07)], outline=outline)
        lathe("scree", "structure", [(0, .34, .79, -.1), (.25, .29, .85, -.14),
                                    (.48, .12, .69, -.09)], outline=outline)
    elif kind == "spire":
        # Basalt organ pipes around a split obelisk with a lit crown.
        lathe("monolith", "structure", [(0, .22), (.69, .125), (.83, .09)], 6)
        lathe("seam", "light", [(.83, .075), (.86, .075)], 6)
        lathe("peak", "accent", [(.86, .09), (1, .008, -.022, 0)], 6)
        for i, h in enumerate((.27, .44, .61, .51, .37)):
            a = math.tau*i/5
            x, y = .22*math.cos(a), .22*math.sin(a)
            lathe(f"column{i}", "ground", [(0, .11, x, y), (h, .058, x, y)], 6)
    elif kind in ("lantern", "tower"):
        tower = kind == "tower"
        lathe("foot", "ground", [(0, .22), (.07, .22), (.1, .17)])
        lathe("shaft", "structure", [(.1, .17), (.62, .113)] if tower else
              [(.1, .095), (.14, .05), (.62, .05)])
        if tower:
            for i, h in enumerate((.22, .4, .56)):
                radius = .17 - (h-.1)*.057/.52
                lathe(f"belt{i}", "accent", [(h, radius+.008), (h+.03, radius+.005)])
        lathe("gallery", "trim", [(.62, .12), (.67, .22), (.7, .22)])
        lathe("lens", "light", [(.7, .147), (.87, .147)])
        for i in range(4):
            a = math.pi*i/2
            block(f"frame{i}", "trim", .15*math.cos(a), .15*math.sin(a),
                  .012, .012, .7, .87)
        lathe("cap", "accent", [(.87, .24), (.89, .24), (.97, .054)])
        lathe("finial", "trim", [(.97, .039), (1, .012)])
    else:
        # Gable section in YZ, extruded from back to front.
        def gable(label, role, depth, section):
            loft(label, role, [[(x, y, z) for y, z in section] for x in (-depth, depth)])

        block("foundation", "ground", 0, 0, .59, .52, 0, .08)
        gable("walls", "structure", .56, [(-.5, .08), (.5, .08), (.5, .56),
                                          (0, .94), (-.5, .56)])
        for sign, side in ((-1, "left"), (1, "right")):
            y = sign*.61
            panel = [(0, .94), (y, .4764), (y, .5364), (0, 1)]
            gable(side+"_roof", "ride", .66, panel if sign > 0 else panel[::-1])
            block(side+"_eave", "accent", 0, y, .66, .015, .45, .486)
            block(side+"_window", "light", .56, sign*.31, .012, .098, .24, .44)
            block(side+"_sill", "trim", .56, sign*.31, .04, .119, .22, .24)
            for i, x in enumerate((-.33, 0, .33)):
                block(f"{side}_pane{i}", "light", x, sign*.5, .093, .013, .24, .44)
        block("door", "trim", .56, 0, .02, .11, .08, .51)
        block("attic", "light", .56, 0, .012, .067, .64, .74)
        block("chimney", "structure", -.26, .32, .073, .073, .61, .93)
        block("cowl", "trim", -.26, .32, .088, .088, .93, .962)
    return objects
