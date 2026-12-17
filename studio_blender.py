"""blender --background --factory-startup --python studio_blender.py -- objects.json output.blend

Writes a new file only. To add to an open scene, call import_scene(data) in
Blender with decoded JSON instead. Colors are material swatches, not VMATs.
"""
import json
from pathlib import Path
import sys


def linear_color(hex_color):
    def linear(v):
        return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4

    raw = bytes.fromhex(hex_color.removeprefix("#"))
    if len(raw) != 3:
        raise ValueError("Expected six-digit RGB color")
    return (*[linear(v/255) for v in raw], 1.)


def geometry(shape):
    if shape["shape"] == "box":
        x, y, z = shape["mins"]
        X, Y, Z = shape["maxs"]
        verts = [(i, j, k) for k in (z, Z) for i, j in ((x,y), (X,y), (X,Y), (x,Y))]
        faces = [[3,2,1,0], [4,5,6,7]]
        faces.extend([i, (i+1)%4, (i+1)%4+4, i+4] for i in range(4))
    elif shape["shape"] == "mesh":
        verts, faces = shape["vertices"], shape["faces"]
    else:
        raise ValueError(f"Unsupported object shape {shape['shape']}")
    # Keep mesh coordinates local for editing and return the pivot separately.
    pivot = tuple((min(axis)+max(axis))*.5 for axis in zip(*verts))
    local = [tuple(x-p for x, p in zip(v, pivot)) for v in verts]
    return pivot, local, faces


def import_scene(data):
    import bpy

    collection = bpy.data.collections.new("Surf Studio")
    bpy.context.scene.collection.children.link(collection)
    materials = {}
    for role, settings in data["roles"].items():
        mat = bpy.data.materials.new("Surf Studio " + role)
        mat.diffuse_color = linear_color(settings["color"])
        materials[role] = mat
    for entry in data["objects"]:
        pivot, verts, faces = geometry(entry["shape"])
        mesh = bpy.data.meshes.new(entry["ref"])
        mesh.from_pydata(verts, [], faces)
        if mesh.validate():
            raise ValueError("Invalid mesh " + entry["ref"])
        mesh.update()
        obj = bpy.data.objects.new(entry["ref"], mesh)
        obj.location = pivot
        obj["studio_role"] = entry["role"]
        mesh.materials.append(materials[entry["role"]])
        collection.objects.link(obj)
    return collection


def main():
    import bpy

    source, destination = map(Path, sys.argv[sys.argv.index("--")+1:])
    if destination.suffix.lower() != ".blend" or destination.exists():
        raise ValueError("Choose an unused .blend output path")
    data = json.loads(source.read_text(encoding="utf-8"))
    if not bpy.app.background:
        raise RuntimeError("Run in background mode or call import_scene(data) directly")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    collection = import_scene(data)
    bpy.context.view_layer.update()
    # The default Blender view spans only a few Hammer units.
    bounds = [tuple(v + offset for v, offset in zip(corner, obj.location))
              for obj in collection.objects for corner in obj.bound_box]
    if not bounds:
        raise ValueError("No scenery to import")
    center = tuple((min(axis)+max(axis))/2 for axis in zip(*bounds))
    span = max(max(axis)-min(axis) for axis in zip(*bounds))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.clip_end = 100000
                space.shading.color_type = "MATERIAL"
                space.region_3d.view_location = center
                space.region_3d.view_distance = span * 1.6
    bpy.ops.wm.save_as_mainfile(filepath=str(destination.resolve()))


if __name__ == "__main__":
    main()
