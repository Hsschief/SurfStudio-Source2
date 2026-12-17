"""Export isolated, editable material samples for Blender without a course."""
import argparse
import copy
import json
from pathlib import Path
from studio_direction import direction
from studio_environment import studies


def gallery(project):
    look = direction(project)
    studies(look)
    objects = []
    for i,scene in enumerate(look['scenes'][:8]):
        for obj in copy.deepcopy(scene.pop('sample')):
            obj['ref'] = f"{i+1}_{scene['form']}_{obj.get('ref','ride')}"
            for point in obj['shape']['vertices']:
                point[0] += (i%3)*2200
                point[1] -= (i//3)*2400
            objects.append(obj)
    return dict(**look,objects=objects)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--studio',type=Path)
    args = parser.parse_args()
    project = (json.loads(args.studio.read_text(encoding='utf-8-sig')) if args.studio else
               dict(art='Village roofs then mountain cliffs then pine forest then interior lamps then harbor tower then void'))
    with args.out.open('x',encoding='utf8') as f:
        json.dump(gallery(project),f,allow_nan=False)
