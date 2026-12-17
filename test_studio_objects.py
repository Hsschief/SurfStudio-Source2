import math
import unittest
from pathlib import Path
import sys

from studio_blender import geometry, linear_color
from studio_objects import KINDS, landmark


class LandmarkTests(unittest.TestCase):
    def test_height_and_pivots(self):
        for kind in KINDS:
            objects = landmark(kind, [12345, -9654, 765], 31, 128, "ridge")
            self.assertEqual(len({o["ref"] for o in objects}), len(objects))
            heights = []
            for obj in objects:
                shape = obj["shape"]
                pivot, verts, faces = geometry(shape)
                self.assertEqual(faces, shape["faces"])
                for v, original in zip(verts, shape["vertices"]):
                    heights.append(original[2])
                    self.assertLess(math.dist(original, [a+b for a,b in zip(v,pivot)]), 1e-8)
            self.assertEqual((min(heights), max(heights)), (765, 893))

    def test_reference_and_yaw(self):
        for kind in KINDS:
            a = landmark(kind, [0,0,0], 0, 500, "a", .75)
            b = landmark(kind, [0,0,0], 90, 500, "b", 1.5)
            for first, second in zip(a,b):
                for (x,y,z), p in zip(first["shape"]["vertices"], second["shape"]["vertices"]):
                    self.assertLess(math.dist(p, [-2*y,2*x,z]), 1e-8)
        for bad in (math.inf, 0, -1, math.nan):
            with self.assertRaises(ValueError):
                landmark("pine", [0,0,0], 0, 128, "x", bad)

    def test_blender_inputs(self):
        pivot, verts, faces = geometry(dict(shape="box", mins=[0,0,0], maxs=[18,24,40]))
        self.assertEqual((pivot,len(verts),len(faces)), ((9,12,20),8,6))
        self.assertEqual(linear_color("#ff0000"), (1,0,0,1))
        self.assertAlmostEqual(linear_color("#808080")[0], .21586, places=5)

    def test_closed_solids_in_hammer_validator(self):
        src = Path(__file__).resolve().parents[1] / "cs2-map-mcp" / "src"
        if not src.exists():
            self.skipTest("Sibling Hammer mesh validator unavailable")
        sys.path.insert(0, str(src))
        try:
            from cs2map.meshops import _mesh_shape
        finally:
            sys.path.pop(0)
        for kind in KINDS:
            for aspect in (.55, 1, 1.75):
                for obj in landmark(kind, [12345,-9654,765], 31, 128, "test", aspect):
                    with self.subTest(kind=kind, aspect=aspect, ref=obj["ref"]):
                        _mesh_shape(obj["shape"], "materials/dev/primary_red.vmat")
