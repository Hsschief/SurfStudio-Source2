"""Turn a surf brief into an editable plan and CS2 Map MCP operations."""
import json
import math
import random
import re

from design_corpus import profile
from design_flow import choose_source, sequence, phrase
from design_features import shape_feature, centers, obstacle_mesh
from design_prompt import parse_prompt
from collision import shell, add_shell_pair

TEXTURES = {
    'concrete': 'concrete/concrete_floor_04',
    'metal': 'metal/hr_metal/hr_metal_corrugated_001',
    'wood': 'hr_massive/wood_planks_1',
    'glass': 'glass/window_opaque_1b',
    'stone': 'cs_italy/hpe_stone_wall_02',
    'tile': 'de_inferno/ground/inferno_tile_floor_03',
    'brick': 'de_cache/brick/ch2_brick_01_base',
    'marble': 'de_mirage/marble/marble_01',
    'grid': 'dev/graygrid',
    'asphalt': 'asphalt/hr_c/hr_asphalt_001',
    'sandstone': 'anubis/sandstone01',
    'sand': 'de_dust/groundsand03',
    'grass': 'de_cache/dirt/ch2_grass_001',
    'snow': 'ground/snow01',
    'gold': 'de_ancient/hr_ancient_wall_plaster_01_gold',
    'dev': 'dev/reflectivity_50',
}
ALIASES = {'steel': 'metal', 'tiles': 'tile', 'wooden': 'wood', 'rock': 'stone'}
THEMES = {'industrial': 'metal', 'coastal': 'wood', 'ruins': 'stone',
          'temple': 'stone', 'futuristic': 'glass', 'minimal': 'dev',
          'desert': 'sandstone', 'ancient': 'marble', 'city': 'asphalt',
          'brutalist': 'concrete', 'sci-fi': 'grid', 'modern': 'glass'}


def palette(brief, corpus, warnings):
    theme = [v for k, v in THEMES.items() if k in brief['style'].lower()]
    result = []
    for word in brief['materials'] or theme or corpus['materials'][:2]:
        key = ALIASES.get(word.lower(), word.lower())
        if key.endswith('.vmat'):
            if not re.fullmatch(r'(?:[\w-]+/)*[\w-]+\.vmat', word, re.I):
                raise ValueError('Expected a relative material path')
            result.append(word if key.startswith('materials/') else 'materials/' + word)
        elif key in TEXTURES:
            result.append('materials/' + TEXTURES[key] + '.vmat')
        elif brief['materials']:
            warnings.append(f"No texture binding for {word}. Supply a .vmat path for exact art.")
    return result or ['materials/' + TEXTURES[k] + '.vmat' for k in theme or ['dev']]


def sketch_turns(points, count):
    """Sample a screen stroke by arc length, preserving relative turns."""
    if not isinstance(points, list) or any(
            not isinstance(p, list) or len(p) != 2 or
            any(type(v) not in (float, int) or not math.isfinite(v) or abs(v)>1e7 for v in p)
            for p in points):
        raise ValueError('Expected a JSON array of [x,y] points')
    lengths = [0.]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    if not lengths[-1]:
        raise ValueError('Draw a longer path')
    samples = []
    j = 1
    for i in range(count+1):
        d = lengths[-1] * (i/count)
        while lengths[j] < d or lengths[j] == lengths[j-1]:
            j += 1
        t = (d-lengths[j-1])/(lengths[j]-lengths[j-1])
        samples.append([a+(b-a)*t for a,b in zip(points[j-1],points[j])])
    angles = [math.degrees(math.atan2(a[1]-b[1], b[0]-a[0]))
              for a,b in zip(samples, samples[1:])]
    return [math.remainder(b-a, 360) for a,b in zip(angles, angles[1:])] + [0]


def advance(p, yaw, distance, fall):
    a = math.radians(yaw)
    return [p[0]+distance*math.cos(a), p[1]+distance*math.sin(a), p[2]-fall]


def build_plan(prompt, seed, sketch=None):
    b = parse_prompt(prompt)
    rng = random.Random(seed)
    rhythm = random.Random(f'flow-{seed}')
    source = choose_source(b,rhythm,prompt)
    stages = b['stages']
    corpus = profile(b['tier'], stages)
    scale = {'short': .55, 'long': 1.5}.get(b['length'], 1)
    seconds = b['seconds'] or round(corpus['seconds']*scale)
    pace = 1.95 if b['tier']==1 else 1.6 if b['tier']<=3 else 1.45
    expressive = bool(re.search(r'\bexpressive[ -]flow\b', prompt, re.I))
    if expressive:
        b['expressive_flow'] = True
        pace *= 2.15
    warnings = []
    if b['seconds'] is None and seconds > 110*pace+1.5*stages:
        seconds = int(110*pace+1.5*stages)
        warnings.append('Shortened the default time budget to fit 110 ramps.')
    count = max(2*stages, len(b['moves']), round((seconds-stages*1.5)/pace))
    if count > 110 or seconds < 3*stages:
        raise ValueError('Use at least 3 seconds per stage and at most 110 ramps per map')
    excluded = b.get('exclude', [])
    if 'drop' in excluded:
        excluded = [*excluded,'plunge']
    if 'fork' in b['moves'] and sketch is None:
        # A fork needs a common approach and a real bank after the merge.
        count = max(count,3*stages,len(b['moves'])+int(b['moves'][0]=='fork')+int(b['moves'][-1]=='fork'))
        if count>110:
            raise ValueError('Too many stages for a fork')
    if len(excluded) and set(excluded) >= {'straight','drop','left','right','slalom','sweep'}:
        raise ValueError('Allow at least one basic ramp type')
    if len(b['moves']) > (seconds-stages*1.5)/pace+1:
        warnings.append('Fitting all the requested turns may exceed the time target.')
    ridge = re.search(r'\b(?:two[- ]sided|double[- ]sided|inverted v|ridge)\b',prompt,re.I)
    textures = palette(b, corpus, warnings)
    sketch_angles = sketch_turns(sketch, count) if sketch is not None else None
    if sketch_angles and b['moves']:
        warnings.append('Sketch overrides text turn cues.')
    ramps = []
    level = (b['tier']-1)/7
    challenge = {'easy': -.25, 'hard': .35}.get(b['difficulty'], 0)
    requested = iter(b['moves'])
    pending = next(requested,None)
    special = ('fork','gate','plunge','kicker','risk')
    features = [m for m in special if m not in excluded]
    random.Random(f'features-{seed}').shuffle(features)
    for s in range(stages):
        n = count//stages + int(s >= stages-count%stages)
        p, yaw, axis = [100.,0.,0.], 0., 0.
        sign = rng.choice([-1,1])
        labels = sequence(source,n,rhythm,b['difficulty'])
        feature = max(range(1,n),key=lambda j:(labels[j]!='carry',-abs(j-n*.6)))
        for i in range(n):
            index = len(ramps)
            # A forgiving entry, a rising middle, then space to line up the exit.
            role = ('launch' if i==0 else 'feature' if i==feature else
                    'recovery' if i==feature+1 or i==n-1 else 'link')
            stress = {'launch':.65,'feature':1,'recovery':.7,'link':.9}[role]
            effort = max(0,min(1, level + challenge + .14*s/max(1, stages-1)))*stress
            turn = 17 + 24*effort
            if expressive:
                turn = rng.uniform(31, 53) + 8*effort
            if sketch_angles is not None:
                delta = max(-75,min(75,sketch_angles[index]))
                move = 'straight' if abs(delta)<3 else 'left' if delta>0 else 'right'
            else:
                prescribed = pending is not None and (pending!='fork' or 0<i<n-1)
                if prescribed:
                    move = pending
                    pending = next(requested,None)
                elif pending=='fork':
                    move = 'straight'
                elif i and i%(6 if expressive else 15) == 0 and 'switchback' not in excluded:
                    move = 'switchback'
                elif (not b['moves'] and n>=6 and features and i==min(feature,n-2)
                      and b['difficulty']!='easy'
                      and (b['tier']>=3 or b['difficulty']=='hard')):
                    move = features[s%len(features)]
                else:
                    move = phrase(labels[i],rhythm,yaw,axis)
                if move in excluded:
                    move = rng.choice([m for m in ('straight','drop','left','right','slalom','sweep')
                                       if m not in excluded])
                if move == 'switchback':
                    delta = axis + (180 if math.cos(math.radians(axis))>0 else -180) - yaw
                    if abs(delta)>245 or abs(delta)<115:
                        delta = math.copysign(180,delta)
                    axis = yaw+delta
                else:
                    direction = sign if abs(yaw-axis)<8 else (1 if yaw<axis else -1)
                    delta = 0 if move in special else {'straight':0,'left':turn,'right':-turn,'drop':0,
                             'slalom':0,'sweep':direction*turn*1.55}[move]
                    if not prescribed and abs(yaw-axis)<=55:
                        delta = max(axis-55,min(axis+55,yaw+delta))-yaw
                    elif abs(yaw+delta-axis)>55:
                        axis = yaw+delta
            width = round(690-290*effort + rng.uniform(-24,24))
            gap = round(240 + 375*effort + rng.uniform(0,120))
            if role=='recovery':
                width += 40
                length_factor = 1.08
            elif role=='feature':
                gap += round(35+100*source['medianSpeedChange'])
                length_factor = 1.05
            else:
                length_factor = 1
            bank = max(47, rng.choice(corpus['angles'])) + round(3*effort)
            length = rng.randint(1150,1450)*({'short':.91,'long':1.1}.get(b['length'],1))
            length *= length_factor
            if expressive and move not in special:
                # Set the gap from the outgoing bank. Climbs get a short catch.
                width = round(width * (1.35 if role=='recovery' else
                                       1.16 if i==0 else rng.uniform(.88,1.24)))
                length *= rng.uniform(1.05,2.35)
                if abs(delta)>2:
                    radius = rng.uniform(2050,2750)
                    length = max(length, abs(math.radians(delta))*radius)
                gap = (rng.randint(530,760) if i==0 or i==n-1 else
                       rng.randint(1050,1450) if move=='drop' or abs(delta)>100 else
                       rng.randint(720,1120))
            if move == 'switchback':
                length = max(length, abs(math.radians(delta))*1180)
            # Keep the inside edge clear of the local center of curvature.
            wave = sign*min(turn*.63,math.degrees(length/(math.pi*width*1.2))) if move == 'slalom' else 0
            segments = max(1, math.ceil((abs(delta)+abs(wave)*4)/5))
            fall = round(min(310,max(160,source['medianDrop']*.4))) if move == 'drop' else 0
            if expressive and move not in special and i:
                if move=='drop':
                    fall = round(min(680, length*.23))
                elif i%3==2 or move=='switchback':
                    fall = -round(min(320,length*.10))
                    gap = rng.randint(530,790)
                if fall:
                    segments = max(segments,16)
            path, headings = [p], [yaw]
            for step in range(1, segments+1):
                t = step/segments
                h = yaw + delta*t + wave*math.sin(2*math.pi*t)
                dz = fall/segments
                if expressive and fall:
                    # Smoothstep keeps both lips tangent to the horizontal.
                    u = (step-1)/segments
                    dz = fall*(t*t*(3-2*t)-u*u*(3-2*u))
                p = advance(p, (headings[-1]+h)/2, length/segments, dz)
                headings.append(h)
                path.append(p)
            yaw += delta
            if abs(delta)>2:
                sign = -1 if delta>0 else 1
            elif rng.random()<.65:
                sign *= -1
            dual = move in ('straight','drop') and (bool(ridge) or (i>0 and (seed+index)%7==0))
            ramps.append(dict(stage=s+1, move=move, role=role, path=path, headings=headings, ridge=dual,
                              side=sign, bank=bank, width=width, gap=gap,
                              material=textures[(s+i//3)%len(textures)]))
            ramp = ramps[-1]
            if move in special:
                p = shape_feature(ramp,effort,textures[(s+i//3+1)%len(textures)])
            descent = rng.randint(370,470)+round(75*effort)
            if expressive and move not in special:
                # Approximate ballistic sag at a nominal 1400 HU/s, with entry margin.
                descent += round(400*(ramp['gap']/1400)**2)
            p = advance(p,yaw,ramp['gap'],descent)
    if pending and sketch is None:
        raise ValueError('Allow more time for the fork approach and rejoin, or request fewer moves')
    pack(ramps, stages)
    if ridge and not any(r['ridge'] for r in ramps):
        warnings.append('A two-sided ridge needs a straight or drop. No eligible ramp in this route.')
    return dict(prompt=prompt, seed=seed, brief=b, seconds=seconds, corpus=corpus, flow=source,
                palette=textures, warnings=warnings, ramps=ramps, sketch=sketch)


def pack(ramps, stages):
    """Pack isolated stage footprints into rows and center the whole map."""
    x = y = row_height = 0
    xmax = 0
    for stage in range(1, stages+1):
        group = [r for r in ramps if r['stage']==stage]
        points = [p for r in group for p in centers(r)]
        xs,ys,zs = zip(*points)
        w,h = max(xs)-min(xs)+4000, max(ys)-min(ys)+4000
        if x+w > 63000:
            x,y,row_height = 0,y+row_height,0
        if w>63000 or y+h>63000 or min(zs)<-59500:
            raise ValueError('Course exceeds map bounds. Try a shorter route or another seed.')
        for p in points:
            p[0] += x+2000-min(xs)
            p[1] += y+2000-min(ys)
            p[2] -= min(zs)/2
        row_height = max(row_height,h)
        x += w
        xmax = max(xmax,x)
    for ramp in ramps:
        for p in centers(ramp):
            p[0] -= xmax/2
            p[1] -= (y+row_height)/2


def zone(p, radii):
    return dict(mins=[x-r for x,r in zip(p,radii)], maxs=[x+r for x,r in zip(p,radii)])


def riding_rows(ramp):
    half = ramp['width']/2
    rise = ramp['side']*half*math.tan(math.radians(ramp['bank']))
    rows = []
    for p,h in zip(ramp['path'], ramp['headings']):
        row = [advance(p, h+90, -half, rise), advance(p, h+90, half, -rise)]
        if ramp['ridge']:
            other = advance(p,h+90,3*half*ramp['side'],abs(rise))
            row.insert(2 if ramp['side']>0 else 0,other)
        rows.append(row)
    return rows


def package(plan, name, stage=None):
    ramps = [r for r in plan['ramps'] if stage is None or r['stage']==stage]
    ops, checkpoints = [], []
    groups = sorted(set(r['stage'] for r in ramps))
    script = 'c2_' + name
    deck_material = plan['palette'][-1]
    for number in groups:
        group = [r for r in ramps if r['stage']==number]
        first, last = group[0]['path'][0], group[-1]
        origin = advance(first,0,-290,-502)
        prefix = 'stage_' + str(number)
        ops.append(dict(op='add_mesh',ref=prefix+'_launch',material=deck_material,
                        shape=dict(shape='box',**zone(advance(origin,0,0,18),[190,310,16]))))
        if number == groups[0]:
            spawn = origin
            start = zone(advance(origin,0,125,-70), [58,315,85])
            spawns = [spawn,advance(spawn,90,48,0)]
            for team, point in zip(['terrorist','counterterrorist'],spawns):
                ops.append(dict(op='add_entity', classname='info_player_'+team,origin=point))
            ops.append(dict(op='add_mode',mode='surf',name=script+'_mode',spawns=spawns,equip=False))
        else:
            ops.append(dict(op='add_entity',classname='info_teleport_destination',origin=origin,
                            keyvalues=dict(targetname=script+'_'+prefix)))
            checkpoints.append(dict(**zone(advance(origin,0,75,-80), [200,312,92]),destination=spawn))
        for i,r in enumerate(group):
            label = prefix+'_bank_'+str(i+1)
            for suffix,face in [('',r),('_shortcut',r.get('shortcut'))]:
                if not face:
                    continue
                rows = riding_rows(face)
                ops.append(dict(op='add_mesh',ref=label+suffix,material=face['material'],
                                options=dict(physicsType='none'),shape=shell(rows,staggered=False,exit_extensions=())))
                add_shell_pair(ops,label+suffix,rows)
            for j,block in enumerate(r.get('obstacles',[])):
                ops.append(dict(op='add_mesh',ref=f'{label}_obstacle_{j}',material=block['material'],
                                shape=obstacle_mesh(block),options=dict(physicsType='mesh')))
        exit_point = advance(last['path'][-1],last['headings'][-1],last['gap']+260,460)
        ops.append(dict(op='add_mesh',ref=prefix+'_landing',material=deck_material,
                        shape=dict(shape='box',**zone(advance(exit_point,0,0,16),[375,375,16]))))
        finish = zone(advance(exit_point,0,0,-150),[350,350,155])
        if number != groups[-1]:
            ops.append(dict(op='add_brush_entity',classname='trigger_teleport',
                            shape=dict(shape='box',**finish),
                            keyvalues=dict(targetname=prefix+'_portal',spawnflags=4097,
                                           target=script+'_stage_'+str(number+1))))
    points = [p for r in ramps for p in centers(r)]
    xs,ys,zs = zip(*points)
    fall = dict(mins=[min(xs)-1900,min(ys)-1900,min(zs)-1250],
                maxs=[max(xs)+1900,max(ys)+1900,min(zs)-1050])
    ops.append(dict(op='add_movement_course',name=script,mode='surf',spawn=spawn,
                    start=start,finish=finish,fall=fall,checkpoints=checkpoints,hud_layout=None))
    return dict(name=name,operations=ops)


def write_design(plan, folder, name, studio_project=None):
    from design_preview import render
    if not re.fullmatch(r'surf_[a-z0-9_]{1,29}',name):
        raise ValueError('Use surf_ followed by 1–29 lowercase letters, digits or underscores')
    folder.mkdir(parents=True,exist_ok=False)

    def write(filename, data):
        path = folder / filename
        path.write_text(json.dumps(data,allow_nan=False,indent=2 if filename=='plan.json' else None),
                        encoding='utf8')
        return path

    write('plan.json',plan)
    (folder/'preview.html').write_text(render(plan),encoding='utf8')
    if studio_project is not None:
        from studio_direction import direction
        from studio_materials import write_materials
        from studio_environment import dress
        look = direction(studio_project)
        paths = write_materials(folder/'content',name,studio_project,look['roles'])

    def export(filename, map_name, stage=None):
        batch = package(plan,map_name,stage)
        if studio_project is not None:
            scene = dress(batch,plan,look,paths,stage)
            if stage is None:
                write('environment.json',scene)
                for warning in scene['warnings']:
                    print(warning)
        return write(filename,batch)

    export('operations.json',name)
    if plan['brief']['stages']>1:
        for n in range(1,plan['brief']['stages']+1):
            export(f'stage_{n}.json',name+'_'+str(n),n)
    print(f"{len(plan['ramps'])} ramps, {plan['seconds']}s target, seed {plan['seed']}. {folder.resolve()}")
    for warning in plan['warnings']:
        print(warning)
