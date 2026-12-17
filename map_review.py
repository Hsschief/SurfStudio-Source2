"""Make a review-only draft, or package a previously reviewed ordinary plan."""
import argparse
import json
import secrets
from pathlib import Path
import course_designer as designer
from design_preview import render
from bank_review import bank_review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['draft','package'])
    parser.add_argument('source', help='brief for draft, approved JSON path for package')
    parser.add_argument('--name', required=True)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--sketch', type=Path)
    parser.add_argument('--studio', type=Path, help='Surf Studio project JSON with embedded aesthetic references')
    args = parser.parse_args()
    project = json.loads(args.studio.read_text(encoding='utf-8-sig')) if args.studio else None
    if not designer.re.fullmatch(r'surf_[a-z0-9_]{1,29}',args.name):
        parser.error('Use a surf_ map name with lowercase letters, digits and underscores.')
    if args.action == 'draft':
        seed = args.seed if args.seed is not None else secrets.randbits(32)
        sketch = json.loads(args.sketch.read_text(encoding='utf-8-sig')) if args.sketch else None
        plan = designer.build_plan(args.source, seed, sketch)
        folder = args.out or Path('artifacts/reviews') / f'{args.name}_{seed}'
        html = render(plan)
        folder.mkdir(parents=True, exist_ok=False)
        if project is not None:
            from studio_direction import direction, scene_for
            look = direction(project)
            look['banks'] = [scene_for(look,i,len(plan['ramps']),r.get('notes',''))
                             for i,r in enumerate(plan['ramps'])]
            (folder/'art-direction.json').write_text(json.dumps(look,indent=2),encoding='utf8')
        (folder/'plan.json').write_text(json.dumps(plan, indent=2),encoding='utf8')
        (folder/'preview.html').write_text(html,encoding='utf8')
        (folder/'bank-review.md').write_text(bank_review(plan),encoding='utf8')
        print((folder/'preview.html').resolve().as_uri())
        return
    plan = json.loads(Path(args.source).read_text(encoding='utf-8-sig'))
    if plan.get('customLayout'):
        parser.error('Use the dedicated layout generator for '+plan['customLayout'])
    for i, r in enumerate(plan['ramps'], 1):
        if r.get('notes'):
            print('Design instructions for bank',i,r['notes'])
    batch = designer.package(plan,args.name)
    for op in batch['operations']:
        shape = op.get('shape',{})
        for point in shape.get('vertices',[]) + [shape.get('mins',[]),shape.get('maxs',[])]:
            if any(abs(x)>=32768 for x in point):
                parser.error('Edited geometry exceeds world bounds. Review the route.')
    folder = args.out or Path('artifacts/approved') / f"{args.name}_{plan['seed']}"
    designer.write_design(plan,folder,args.name,studio_project=project)
    (folder/'bank-review.md').write_text(bank_review(plan),encoding='utf8')


if __name__ == '__main__':
    main()
