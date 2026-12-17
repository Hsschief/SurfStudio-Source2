"""Dress an approved course from its exact bank profiles. Never edit collision."""
import math
from PIL import ImageColor
from studio_direction import scene_for
from studio_objects import landmark


def mix(a, b, t):
    return [x+(y-x)*t for x,y in zip(a,b)]


def sweep(profiles):
    """Triangulated, watertight loft of convex four-corner cross sections."""
    verts = [p for row in profiles for p in row]
    faces = [[3,2,1,0]]
    for start in range(0,len(verts)-4,4):
        for k in range(4):
            a,b = start+k,start+(k+1)%4
            faces.extend([[a,b,b+4],[a,b+4,a+4]])
    faces.append(list(range(len(verts)-4,len(verts))))
    # Orient the end cap away from the direction of travel.
    a,b,c,d = [verts[i] for i in (0,1,2,4)]
    u,v,w = [[x-y for x,y in zip(p,a)] for p in (b,c,d)]
    det = sum(w[i]*(u[i-2]*v[i-1]-u[i-1]*v[i-2]) for i in range(3))
    if det<0:
        faces = [f[::-1] for f in faces]
    return dict(shape='mesh', vertices=verts, faces=faces)


def inside(vertices):
    return all(abs(x)<32768 for p in vertices for x in p)


def bank_objects(rows, scene, prefix, floor, warnings, *, scenery=True):
    """Rows are ordered from one outside edge to the other, as in riding_rows."""
    out = []
    aliases = scene.get('aliases',{})
    def add(tag,role,profiles):
        shape = sweep(profiles)
        if inside(shape['vertices']):
            out.append(dict(ref=prefix+'_'+tag,role=aliases.get(role,role),shape=shape))
        else:
            warnings.append(prefix+' skipped '+tag+' at world boundary')

    def down(p,z):
        return [*p[:2],p[2]-z]

    def foot(p):
        return [*p[:2],floor]

    def offset(row, distance, height=0, edge=None):
        a,b = row[0],row[-1]
        p = row[side if edge is None else edge]
        return [*(x+distance*(v-u)/math.dist(a[:2],b[:2]) for x,u,v in zip(p[:2],a,b)), p[2]+height]

    form = scene['form']
    side = 0 if rows[0][0][2]>rows[0][-1][2] else -1
    sign = -1 if side==0 else 1
    detached = form in ('arcade','grotto')
    # Artist-selected edge offsets. Replay distances were measured from the
    # moving rider, so they cannot be used directly as these offsets.
    setback = 120 if form=='grotto' else 224
    # Backfill follows the full bank even when grade and heading change.
    for k in range(len(rows[0])-1):
        profiles, stripes = [], []
        for row in rows:
            a,b = row[k:k+2]
            if detached:
                profiles.append([down(a,2),down(b,2),down(b,68),down(a,68)])
            elif form=='fin':
                profiles.append([down(a,2),down(b,2),down(mix(a,b,.62),256),down(mix(a,b,.38),256)])
            else:
                profiles.append([down(a,2),down(b,2),foot(b),foot(a)])
            high,low = sorted((a,b),key=lambda p:-p[2])
            inner = mix(high,low,min(.08,22/math.dist(high,low)))
            stripes.append([down(high,-1),down(inner,-1),down(inner,1),down(high,1)])
        add('body'+str(k),'trim' if detached else 'structure',profiles)
        add('lip'+str(k),'accent',stripes)

    # A shed roof gets a rear pitch. On a full bank the second pitch already exists.
    if form=='roof' and len(rows[0])==2:
        add('pitch','ride',[[r[side],offset(r,sign*176,-144),
                             foot(offset(r,sign*176)),foot(r[side])] for r in rows])
    if form in ('wall','cliff','terrace','quay') and len(rows[0])==2:
        depth = dict(cliff=260,wall=112,terrace=175,quay=100)[form]
        height = dict(cliff=-64,wall=160,terrace=-36,quay=-22)[form]
        add('back','structure',[[offset(r,0,min(height,-2)),offset(r,sign*depth,height),
                                 foot(offset(r,sign*depth)),foot(r[side])] for r in rows])
    for edge,direction in ((0,-1),(-1,1)):
        if edge==side and len(rows[0])==2 and form!='fin' and not detached:
            continue
        def band(tag,role,z,h,depth):
            add(tag+str(abs(edge)),role,[[offset(r,0,z,edge),offset(r,direction*depth,z,edge),
                                         offset(r,direction*depth,z-h,edge),offset(r,0,z-h,edge)] for r in rows])
        band('eave','trim',-3,30,24)
        if form in ('roof','wall','quay'):
            band('sill','trim',-192,14,12)
            # Recessed light rhythm under the eave, never above the ride.
            for j,(a,b) in enumerate(zip(rows,rows[1:])):
                length = math.dist(a[edge],b[edge])
                n = max(1,round(length/256))
                if length/n < 92:
                    continue
                for i in range(n):
                    ends = [mix(offset(a,direction*3,-85,edge),offset(b,direction*3,-85,edge),(i+t)/n)
                            for t in (.22,.78)]
                    inner = [mix(offset(a,0,-85,edge),offset(b,0,-85,edge),(i+t)/n) for t in (.22,.78)]
                    add(f'pane{abs(edge)}_{j}_{i}','light',[[p,q,down(q,68),down(p,68)] for p,q in zip(ends,inner)])
    if not scenery:
        return out
    if detached:
        # Leave a continuous slot of air. Repeat the trim and ridge color on
        # the independent wall so they stay in view during the transfer.
        def wall_point(row,depth,z):
            return offset(row,sign*(setback+depth),z)
        height = 150 if form=='arcade' else 240
        add('screen','structure',[[wall_point(r,0,height),wall_point(r,108,height),
                                   foot(wall_point(r,108,0)),foot(wall_point(r,0,0))] for r in rows])
        for tag,role,z,h,d in [('cap','trim',height,30,14),('inlay','accent',-55,13,6),
                               ('course','trim',-116,30,10)]:
            add(tag,role,[[wall_point(r,0,z),wall_point(r,-d,z),
                           wall_point(r,-d,z-h),wall_point(r,0,z-h)] for r in rows])
        # Keep the gap intact around props as well, even on curved banks.
        for j,t in enumerate((.18,.5,.82)):
            u=t*(len(rows)-1)
            k=int(u)
            row=[mix(a,b,u-k) for a,b in zip(rows[k],rows[k+1])]
            base=wall_point(row,54,height)
            kind=scene['landmark']
            parts=landmark(kind,base,0, [210,315,245][j], prefix+f'_motif{j}',
                           min(.75,scene['aspect']),scene.get('profile'))
            if all(inside(o['shape']['vertices']) for o in parts):
                for o in parts:
                    role=o['role']
                    o['role']=aliases.get('object',aliases.get(role,role)) if role in ('structure','ground','foliage') else aliases.get(role,role)
                out.extend(parts)
            else:
                warnings.append(prefix+' omitted wall motif at world boundary')
    if scene['enclosed']:
        ceiling = max(p[2] for row in rows for p in row)+1050
        def top(row,d,z):
            return [*offset(row,d,edge=0 if d<0 else -1)[:2],ceiling+z]
        for s in [-1,1]:
            add('gallery'+str(s+1),'structure',[[top(r,s*480,0),top(r,s*512,0),
                foot(top(r,s*512,0)),foot(top(r,s*480,0))] for r in rows])
        add('ceiling','trim',[[top(r,-512,0),top(r,512,0),top(r,512,40),top(r,-512,40)] for r in rows])

    if detached:
        return out
    # A grounded focal prop and a smaller repeat on landscape stretches.
    for j,t in enumerate([.66,.22] if form in ('terrace','cliff') else [.65]):
        u = t*(len(rows)-1)
        k = int(u)
        row = [mix(a,b,u-k) for a,b in zip(rows[k],rows[k+1])]
        size = (350 if scene['enclosed'] else 760) * (.64 if j else 1)
        kind = 'boulder' if j and form=='cliff' else scene['landmark']
        distance = 305 if scene['enclosed'] else 760
        base = offset(row,sign*distance,-140)
        if form=='fin':
            base[2] -= 220
        yaw = math.degrees(math.atan2(row[side][1]-base[1],row[side][0]-base[0]))
        tag = prefix+f'_landmark{j}'
        # Keep wide images from pushing the prop back over the riding edge.
        extent = dict(boulder=1.25,house=.68,silhouette=.52).get(kind,.4)
        size = min(size,(distance-60)/(extent*min(scene['aspect'],1.75)))
        parts = landmark(kind,base,yaw,size,tag,scene['aspect'],scene.get('profile'))
        for part in parts:
            role = part['role']
            if 'object' in aliases and role in ('foliage','structure','ground'):
                part['role'] = aliases['object']
            else:
                part['role'] = aliases.get(role,role)
        radius = max(size*.36,size*extent*min(scene['aspect'],1.75))
        if form!='fin':
            pad = []
            for dz in (-radius,radius):
                a = math.radians(yaw)
                def corner(x):
                    return [base[0]+x*math.cos(a)-dz*math.sin(a),
                            base[1]+x*math.sin(a)+dz*math.cos(a),base[2]]
                # Extend the ledge back to the rear pitch or supporting wall.
                p,q = corner(-radius),corner(distance-4)
                pad.append([p,q,foot(q),foot(p)])
            parts.append(dict(ref=tag+'_plinth',role=aliases.get('structure','structure'),shape=sweep(pad)))
        if all(inside(o['shape']['vertices']) for o in parts):
            out.extend(parts)
        else:
            warnings.append(tag+' outside world bounds, omitted')
    return out


def dress(batch,plan,look,paths,stage=None):
    """Apply only to visible refs. Keep base/staggered clip meshes intact."""
    from course_designer import riding_rows
    ops = batch['operations']
    by_ref = {o['ref']:o for o in ops if 'ref' in o}
    objects, banks, warnings = [], [], list(look['warnings'])
    ops.append(dict(op='lighting_preset',preset=look['lighting']))
    groups = {}
    for i,r in enumerate(plan['ramps']):
        if stage is None or stage==r['stage']:
            groups.setdefault(r['stage'],[]).append((i,r))
    for number,group in groups.items():
        prefix = 'stage_'+str(number)
        profiles = [(i,r,prefix+'_bank_'+str(j)+suffix,riding_rows(face),bool(suffix))
                    for j,(i,r) in enumerate(group,1)
                    for suffix,face in [('',r),('_shortcut',r.get('shortcut'))] if face]
        points = [p for _,_,_,rows,_ in profiles for row in rows for p in row]
        floor = max(-16320,min(p[2] for p in points)-620)
        if floor>=min(p[2] for p in points)-200:
            raise ValueError('Too little world depth for scenery beneath '+prefix)
        def paint(ref,role):
            op = by_ref[ref]
            op['material']=paths[role]
            objects.append(dict(ref=ref,shape=op['shape'],role=role))
        for deck in ('_launch','_landing'):
            paint(prefix+deck,'trim')
        if look['environment']!='Void' and look['theme']!='void':
            xs,ys,_ = zip(*points)
            corners = [[max(-16370,min(xs)-1900),max(-16370,min(ys)-1900),floor-36],
                       [min(16370,max(xs)+1900),min(16370,max(ys)+1900),floor]]
            objects.append(dict(ref=prefix+'_ground',role='ground',
                                shape=dict(shape='box',mins=corners[0],maxs=corners[1])))
        for i,r,label,rows,shortcut in profiles:
            scene = scene_for(look,i,len(plan['ramps']),r.get('notes',''))
            paint(label,scene['aliases'].get('ride','ride'))
            banks.append(dict(ref=label,**scene))
            objects.extend(bank_objects(rows,scene,label,floor,warnings,scenery=not shortcut))
            if not shortcut and (scene['enclosed'] or look['lighting'] in ('night','indoor')):
                origin = list(r['path'][len(rows)//2])
                origin[2] += 440
                if inside([origin]):
                    ops.append(dict(op='add_light',origin=origin,brightness=4800,range=1600,
                                    color=list(ImageColor.getrgb(look['roles']['light']['color'])),shadows=False,model=False))
    for obj in objects:
        if obj['ref'] not in by_ref:
            ops.append(dict(op='add_mesh',ref=obj['ref'],material=paths[obj['role']],
                            shape=obj['shape'],options=dict(physicsType='none')))
    return dict(**{**look,'warnings':warnings},banks=banks,objects=objects,materials=paths)


def studies(look):
    """Isolated material samples. No course, collision, or build operations."""
    rows = [[[x,-220,0],[x,220,490]] for x in (-650,650)]
    ride = sweep([[a,b,[*b[:2],488],[*a[:2],-2]] for a,b in rows])
    for scene in look['scenes'][:8]:
        sample = bank_objects(rows,scene,'sample',-400,look['warnings'])
        # Cut away the near wall and ceiling for inspection.
        scene['sample'] = [dict(role=scene['aliases'].get('ride','ride'),shape=ride)]+[
            o for o in sample if o['ref'] not in ('sample_gallery0','sample_ceiling')]
