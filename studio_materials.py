"""Local Surf Studio reference analysis and CS2 source material generation.

Sample statistics only. Neither image bytes nor EXIF data go into the addon.
"""
import base64
import hashlib
import io
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageColor, ImageOps

SIZE = 512
# Impact/footstep surface, roughness and metalness. No collision overrides.
FINISHES = {
    'stone': ('rock', .82, 0),
    'tile': ('tile', .35, 0),
    'timber': ('wood', .65, 0),
    'panel': ('metal', .43, .38),
    'foliage': ('grass', .84, 0),
    'plain': ('concrete', .68, 0),
    'glow': ('glass', .26, 0),
}


def _measure(url):
    header, _, data = url.partition(',')
    if not re.fullmatch(r'data:image/(png|jpeg|webp);base64', header) or len(data) > 32 * 1024**2:
        raise ValueError('Expected an embedded PNG, JPEG or WebP up to 24 MiB')
    with Image.open(io.BytesIO(base64.b64decode(data, validate=True)),
                    formats=['PNG', 'JPEG', 'WEBP']) as src:
        if src.width * src.height > 24_000_000:
            raise ValueError('Image exceeds 24 megapixels')
        src.thumbnail((512, 512))
        img = ImageOps.exif_transpose(src).convert('RGBA')
    aspect = round(img.width / img.height, 4)
    img.thumbnail((256, 256))
    rgba = np.asarray(img)
    visible = rgba[:, :, 3] > 32
    pixels = rgba[visible, :3]
    if not len(pixels):
        raise ValueError('Image is transparent')
    quant = Image.fromarray(pixels[None, :, :]).quantize(6)
    palette = quant.getpalette()
    colors = ['#%02x%02x%02x' % tuple(palette[3*i:3*i+3])
              for count, i in sorted(quant.getcolors(), reverse=True) if count]
    light = np.asarray(img.convert('L'), dtype=float) / 255
    gradients = []
    for axis, adjacent in enumerate((visible[1:] & visible[:-1], visible[:, 1:] & visible[:, :-1])):
        pairs = np.diff(light, axis=axis)[adjacent]
        gradients.append(float(np.abs(pairs).mean()) if pairs.size else 0.)
    metrics = dict(colors=colors, aspect=aspect, contrast=round(float(light[visible].std()), 4),
                   detail=round(sum(gradients) / 2, 4))
    # Sample the outer contour of a transparent cutout in bottom-up order.
    ys,xs = np.where(visible)
    height = int(ys.max()-ys.min()+1)
    if height>=12 and visible.mean()<.96:
        profile = []
        center = (int(xs.min())+int(xs.max()))/2
        scale = max(height, int(xs.max()-xs.min()+1))
        for band in np.array_split(visible[ys.min():ys.max()+1][::-1],min(height,24)):
            cols = np.flatnonzero(band.any(axis=0))
            if not len(cols):
                break
            lo,hi = int(cols[0]),int(cols[-1])
            profile.append([round((lo+hi-2*center)/(2*scale),4),round((hi-lo+1)/(2*scale),4)])
        if len(profile)==min(height,24):
            metrics['profile']=profile
    return metrics


def analyze_references(project):
    """Index matches the original Studio array, including notes-only entries."""
    out = []
    for index, ref in enumerate(project.get('references', [])):
        item = dict(index=index, target=ref.get('target', 'Overall style'),
                    note=ref.get('note', ''), name=ref.get('name', ''))
        try:
            item.update(_measure(ref['dataURL']) if ref.get('dataURL')
                        else dict(colors=[], missing=True))
        except (ValueError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
            raise ValueError(f'Invalid reference #{index + 1}: {exc}') from exc
        out.append(item)
    return out


def _textures(pattern, color, ref):
    # Interpolate periodic random grids at several scales, including across
    # the last/first pixel boundary. Never mirror a photograph across a surface.
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(pattern.encode()).digest()[:8], 'big'))
    y, x = np.indices((SIZE, SIZE), dtype=np.float32) / SIZE

    def noise(rows, cols):
        cells = rng.uniform(-1, 1, (rows, cols)).astype(np.float32)
        def weights(t, n):
            i = (t * n).astype(int)
            f = t * n - i
            return i, (i + 1) % n, f * f * (3 - 2 * f)
        j, k, v = weights(y[:, 0, None], rows)
        i, h, u = weights(x[0], cols)
        return ((cells[j, i] * (1-u) + cells[j, h] * u) * (1-v)
                + (cells[k, i] * (1-u) + cells[k, h] * u) * v)

    grain = rng.uniform(-1, 1, x.shape)
    cloud = noise(6, 6) + .5 * noise(18, 18)
    relief = .02 * cloud
    if pattern == 'stone':
        vein = np.sin(np.pi * (4*x + 2*y + cloud))
        relief = .13 * cloud + .07 * noise(66, 66) - .12 * np.exp(-60*vein**2)
    elif pattern == 'foliage':
        relief = .19 * cloud + .27 * noise(42, 26) + .10 * noise(110, 75)
    elif pattern in ('panel', 'tile', 'timber'):
        rows, cols = {'panel': (4, 2), 'tile': (8, 8), 'timber': (8, 2)}[pattern]
        v = y * rows
        u = x * cols + (.5 * np.floor(v) if pattern == 'timber' else 0)
        seam = np.minimum(abs(v - np.round(v)) / rows, abs(u - np.round(u)) / cols)
        relief -= .34 * np.clip(1 - SIZE * seam / 2.5, 0, 1)
        relief += rng.uniform(-.05, .05, (rows, cols))[v.astype(int), u.astype(int) % cols]
        if pattern == 'timber':
            relief += .08 * noise(110, 4) + .035 * np.sin(2*np.pi*(y*88 + cloud))

    relief *= .8 + min(2 * ref.get('contrast', .1), .55)
    relief += grain * (.007 + min(.065, ref.get('detail', .03)) * .5)
    base = np.asarray(ImageColor.getrgb(color), dtype=float)
    rgb = base + relief[..., None] * np.maximum(base, 45)
    if ref.get('colors'):
        # Let reference hues enter the grain without replacing a custom base.
        swatches = np.array([ImageColor.getrgb(c) for c in ref['colors']])
        rgb += (cloud - cloud.mean())[..., None] * (swatches.mean(axis=0) - base) * .12
    dy, dx = [np.roll(relief, -1, a) - np.roll(relief, 1, a) for a in (0, 1)]
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    rough = FINISHES[pattern][1] - .28 * relief
    maps = dict(color=rgb, normal=(normal+1)*127.5, rough=rough*255)
    if pattern == 'glow':
        maps['illum'] = np.full_like(x, 255)
    return maps


def _vmat(path, pattern):
    surface, _, metal = FINISHES[pattern]
    glow = f'''
    F_SELF_ILLUM 1
    g_flSelfIllumScale "1.000"
    g_flSelfIllumBrightness "1.000"
    g_flSelfIllumAlbedoFactor "1"
    g_vSelfIllumTint "[1 1 1 0]"
    TextureSelfIllumMask "{path}_illum.png"''' if pattern == 'glow' else ''
    return f'''Layer0
{{
    shader "csgo_complex.vfx"
    TextureColor "{path}_color.png"
    TextureNormal "{path}_normal.png"
    TextureRoughness "{path}_rough.png"
    g_flMetalness "{metal}"
    g_nTextureAddressModeU "0"
    g_nTextureAddressModeV "0"{glow}
    SystemAttributes
    {{
        PhysicsSurfaceProperties "{surface}"
    }}
}}
'''


def write_materials(folder: Path, namespace: str, project: dict, roles: dict):
    """Write editable source assets only. Return addon-relative VMAT paths."""
    refs = analyze_references(project)
    for name in [namespace, *roles]:
        if not isinstance(name, str) or not re.fullmatch('[a-z0-9_][a-z0-9_-]{0,63}', name):
            raise ValueError(f'Invalid material identifier {name!r}')
    for role, spec in roles.items():
        index = spec.get('reference')
        if index is not None and (type(index) is not int or not 0 <= index < len(refs)):
            raise ValueError(f'Unknown reference for {role}')
        if spec.get('pattern') not in FINISHES or not re.fullmatch('#[0-9a-fA-F]{6}', spec.get('color', '')):
            raise ValueError(f'Invalid material settings for {role}')
    directory = Path('materials', 'surf_studio', namespace)
    out = Path(folder) / directory
    out.mkdir(parents=True, exist_ok=True)
    paths = {}
    for role, spec in roles.items():
        index = spec.get('reference')
        ref = refs[index] if index is not None else {}
        maps = _textures(spec['pattern'], spec['color'], ref)
        for suffix, pixels in maps.items():
            img = Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))
            img.save(out / f'{role}_{suffix}.png')
        path = (directory / role).as_posix()
        (out / f'{role}.vmat').write_text(_vmat(path, spec['pattern']), encoding='utf-8')
        paths[role] = path + '.vmat'
    return paths
