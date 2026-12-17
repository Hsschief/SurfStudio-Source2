import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT/'design_flow.json'
LABELS = ('carry','carve','reverse','dive')


def choose_source(brief, rng, prompt):
    data = json.loads(OUTPUT.read_text())
    for m in data:
        if re.search(r'\b(?:surf_)?'+m['name'][5:]+r'\b',prompt,re.I):
            return m
    candidates = [m for m in data if m['linear']==(brief['stages']==1)]
    weights = [1/(1+abs(m['tier']-brief['tier'])) for m in candidates]
    return rng.choices(candidates,weights)[0]


def sequence(source, count, rng, difficulty):
    """Sample aggregate transitions, with a contrasting feature and recovery."""
    if count<2:
        raise ValueError('Need a launch and a feature')
    labels = ['carry']
    for i in range(1,count):
        weights = source['transitions'].get(labels[-1],source['counts'])
        choices = [weights.get(k,0)+.5 for k in LABELS]
        if difficulty=='easy':
            choices[0] *= 1.6
        if difficulty=='hard':
            choices[2] *= 1.6
        if i>=2 and labels[-2]==labels[-1]:
            choices[LABELS.index(labels[-1])] = 0
        labels.append(rng.choices(LABELS,choices)[0])
    if count>=4:
        labels[-1]='carry'
    if len(set(labels))==1:
        labels[count//2]=rng.choice(['carve','reverse','dive'])
    return labels


def phrase(label, rng, yaw, axis):
    if label=='carry':
        return 'straight'
    if label=='dive':
        return 'drop'
    if label=='reverse':
        return 'slalom'
    if rng.random()<.45:
        return 'sweep'
    return 'left' if yaw<axis or (yaw==axis and rng.random()<.5) else 'right'
