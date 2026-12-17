"""Specialty surf geometry. All local distances are in Source units."""
import math


def local(origin, yaw, x, y=0, z=0):
    a = math.radians(yaw)
    c,s = math.cos(a),math.sin(a)
    return [origin[0]+x*c-y*s,origin[1]+x*s+y*c,origin[2]+z]


def shape_feature(r, effort, accent):
    """Reshape a straight slot and return the shared outgoing transfer origin."""
    start, end = r['path'][0], r['path'][-1]
    yaw = r['headings'][0]
    move = r['move']
    width = r['width']
    if move=='fork':
        # Reserve the straight chord for the short, narrow line. The outside
        # bank bends away from a solid central fin before turning back in.
        span = 2150
        side = r['side']
        broad = max(520,width)
        narrow = round(320-125*effort)
        inset = round(155+150*effort)
        r.update(width=broad,side=-side,path=[],headings=[])
        for i in range(21):
            t = i/20
            offset = broad/2+60+360*math.sin(math.pi*t)
            slope = side*360*math.pi/span*math.cos(math.pi*t)
            r['path'].append(local(start,yaw,span*t,side*offset))
            r['headings'].append(yaw+math.degrees(math.atan(slope)))
        r['shortcut'] = dict(path=[local(start,yaw,x,-side*(narrow/2+60))
                                   for x in (inset,span-inset)],
                             headings=[yaw,yaw],width=narrow,bank=min(62,r['bank']+4),
                             material=accent,side=side,ridge=False,inset=inset)
        r['obstacles'] = [dict(center=local(start,yaw,span/2), yaw=yaw,
                               size=[390,94,1460], material=accent)]
        return local(start,yaw,span)
    if move in ('plunge','kicker'):
        plunge = move=='plunge'
        span = 1920 if plunge else 1450
        # Smooth tangents at both ends of a dive. The kicker exits uphill.
        height = -(620+240*effort) if plunge else 135+55*effort
        r['headings'] = [yaw]*21
        r['path'] = [local(start,yaw,t*span,0,height*(t*t*(3-2*t) if plunge else t**3))
                     for t in (i/20 for i in range(21))]
        return r['path'][-1]
    if move=='risk':
        r['width'] = round(width*.78)
        r['gap'] += round(250+160*effort)
    if move=='gate':
        x = math.dist(start,end)/2
        clearance = round(165-85*effort)
        half = width/2+clearance
        top = width/2*math.tan(math.radians(r['bank']))+clearance+88
        r['obstacles'] = [dict(center=local(start,yaw,x,y,z),yaw=yaw,size=size,material=accent)
                          for y,z,size in ((-half-40,0,[128,80,2*top]),
                                           (half+40,0,[128,80,2*top]),
                                           (0,top+40,[128,2*half+160,80]))]
    return end


def obstacle_mesh(block):
    x,y,z = [v/2 for v in block['size']]
    points = [local(block['center'],block['yaw'],u,v,w) for w in (-z,z)
              for u,v in [(-x,-y),(x,-y),(x,y),(-x,y)]]
    return dict(shape='mesh',vertices=points,
                faces=[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])


def centers(ramp):
    yield from ramp['path']
    if 'shortcut' in ramp:
        yield from ramp['shortcut']['path']
    for block in ramp.get('obstacles',[]):
        yield block['center']
