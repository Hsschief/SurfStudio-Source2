import base64
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

from studio_materials import FINISHES, SIZE, analyze_references, write_materials


def sample():
    image = Image.new('RGBA', (64, 16), '#112233')
    image.paste('#ffbb00', (40, 0, 52, 16))
    image.paste((255, 255, 255, 0), (52, 0, 64, 16))
    png = io.BytesIO()
    image.save(png, 'PNG')
    url = 'data:image/png;base64,' + base64.b64encode(png.getvalue()).decode()
    return dict(references=[dict(target='Walls', name='photo.png', note='slate', dataURL=url),
                            dict(target='Floor', name='sand.jpg')])


class MaterialTest(unittest.TestCase):
    def test_palette(self):
        wall, floor = analyze_references(sample())
        self.assertEqual(wall['colors'], ['#112233', '#ffbb00'])
        self.assertEqual(wall['note'], 'slate')
        self.assertEqual(wall['aspect'], 4)
        self.assertTrue(floor['missing'])
        self.assertEqual(floor['index'], 1)
        self.assertNotIn('dataURL', wall)

    def test_assets(self):
        roles = {k: dict(pattern=k, reference=0, color='#7d9280') for k in FINISHES}
        with TemporaryDirectory() as d:
            folder = Path(d)
            paths = write_materials(folder, 'test', sample(), roles)
            for role, path in paths.items():
                self.assertEqual(path, f'materials/surf_studio/test/{role}.vmat')
                shader = (folder / path).read_text()
                self.assertEqual('F_SELF_ILLUM 1' in shader, role == 'glow')
                for suffix in ['color', 'rough', 'normal'] + (['illum'] if role == 'glow' else []):
                    texture = path[:-5] + '_' + suffix + '.png'
                    self.assertIn(texture, shader)
                    with Image.open(folder / texture) as image:
                        self.assertEqual(image.size, (SIZE, SIZE))
                        array = np.asarray(image, dtype=float)
                    if suffix == 'normal':
                        self.assertGreater(array[:, :, 2].min(), 200)
                    if suffix == 'color':
                        # Tile boundaries can contain intentional joints. Check
                        # that their gradients are no sharper than internal ones.
                        for axis in [0, 1]:
                            delta = np.abs(np.roll(array, 1, axis) - array)
                            self.assertLessEqual(delta.take(0, axis=axis).mean(),
                                                 delta.take(range(1, SIZE), axis=axis).mean(axis=(1-axis, 2)).max()*1.3)

            color = folder / 'materials/surf_studio/test/timber_color.png'
            first = color.read_bytes()
            wood = dict(timber=roles['timber'])
            write_materials(folder, 'test', sample(), wood)
            self.assertEqual(first, color.read_bytes())
            wood['timber']['reference'] = None
            write_materials(folder, 'test', sample(), wood)
            self.assertNotEqual(first, color.read_bytes())

    def test_rejected(self):
        with self.assertRaises(ValueError):
            analyze_references(dict(references=[dict(dataURL='file:///no.png')]))
        with TemporaryDirectory() as d:
            for name, idx in [('../escape', None), ('wall', -1), ('wall', 5)]:
                with self.assertRaises(ValueError):
                    write_materials(Path(d), 'test', sample(),
                                    {name: dict(color='#123456', pattern='tile', reference=idx)})
            self.assertFalse(list(Path(d).iterdir()))


if __name__ == '__main__':
    unittest.main()
