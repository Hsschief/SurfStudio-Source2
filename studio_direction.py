"""Offline interpretation of the Studio project. No map or file writes."""
import re
from PIL import ImageColor

# motif, architecture, landmark, material, palette, progression
THEMES = {
    'courtyard': ('courtyard garden gardens', 'arcade', 'pine', 'stone',
                  'e3d3b7 968673 383830 cba675 526945 ffe4ad 6d7851', ['Orchard', 'Garden walk', 'Fountain court']),
    'cavern': ('caverns? caves? grotto', 'grotto', 'spire', 'panel',
                'e8d697 363643 626385 878be3 668799 f1d490 282835', ['Cave mouth', 'Crystal gallery', 'Beacon chamber']),
    'forest': ('trees? woods? forest woodland canopy pines? jungle grove', 'terrace', 'pine', 'timber',
               'b7c9a4 524337 897554 e3b965 28634a ffe2ae 344738', ['Trailhead', 'Canopy walk', 'Sunlit clearing']),
    'mountain': ('mountains? cliffs? peaks? alpine glacier canyon valley rock mountainside', 'cliff', 'spire', 'stone',
                 'c4d6da 596675 354756 f2a861 47665d ffedc7 475360', ['Foothills', 'Ravine', 'Summit beacon']),
    'village': ('roofs? rooftops? houses? village town chalet pagoda temple city', 'roof', 'house', 'tile',
                'bd6450 e3c49b 594139 f7c563 52674a ffdc8e 736458', ['Old gate', 'Market roofs', 'Bell tower']),
    'interior': ('room indoor interior hall gallery station lab factory warehouse neon tunnel', 'wall', 'lantern', 'panel',
                 '8aa2ba 32394e 596780 44dcf1 516969 ffb772 242a39', ['Entry hall', 'Service gallery', 'Reactor']),
    'void': ('void space orbit cosmic', 'fin', 'tower', 'panel',
             '9995ce 232039 4a4076 f082cf 4b527e 96ebff 201934', ['Dock', 'Orbital array', 'Signal relay']),
    'harbor': ('harbou?r water sea coastal ocean docks? port canal', 'quay', 'tower', 'timber',
               'dcc194 435360 895745 f48853 356458 ffe3b3 245972', ['Pier', 'Flood channel', 'Lighthouse']),
}
TARGET = dict(ride='Ramps', structure='Walls', trim='Walls', accent='Ramps',
              foliage='Objects', light='Lighting', ground='Floor')
OBJECTS = dict(pine='trees? pines? firs?', house='houses? cabins? chalets?', tower='towers? beacon lighthouse',
               boulder='boulders? rocks?', lantern='lanterns? lamps?', spire='spires? peaks?')
ROLE = dict(ride='ramps?|ride|roof|surface', structure='walls?|structure|concrete', trim='trim|frames?',
            accent='edges?|accent|rim|stripe', light='light(?:ing|s)?|glow', ground='floor|ground|water',
            foliage='trees?|foliage|leaves')
FINISH = dict(timber='wood wooden timber cedar planks?',stone='stone granite marble concrete slate',
              tile='tiles? tiled ceramic',panel='metal steel panels? metallic',glow='glow glowing emissive',plain='plain matte')
COLOR = r'#[a-f0-9]{6}\b|\b(?:' + '|'.join(ImageColor.colormap) + r'|teal|charcoal|cream|sand|mint|lavender)\b'
CUSTOM = dict(charcoal='#34383e',cream='#fff1cd',sand='#dcc695',mint='#9ae7be')


def matches(text, words):
    return re.search(r'\b(?:' + words.replace(' ', '|') + r')\b', text, re.I)


def theme_for(text, fallback):
    hits = [(m.start(), key) for key, data in THEMES.items() if (m := matches(text, data[0]))]
    return min(hits)[1] if hits else fallback


def explicit_colors(text):
    colors = {}
    for clause in re.split(r'[,;\n.]|\band\b', text.lower()):
        for m in re.finditer(COLOR, clause):
            color = CUSTOM.get(m[0],m[0])
            value = '#%02x%02x%02x' % ImageColor.getrgb(color)
            # "blue walls" and "walls in blue" both work.
            after = clause[m.end():].strip()
            before = clause[:m.start()].strip()
            role = next((k for k,v in ROLE.items() if re.match(r'(?:'+v+r')\b',after)), None)
            role = role or next((k for k,v in ROLE.items() if re.search(r'\b(?:'+v+r')(?:\s+(?:in|are|is))?[:= ]*$',before)), None)
            role = role or next((k for k in ['ride','structure','accent'] if k not in colors), None)
            if role:
                colors[role] = value
    return colors


def detached(text):
    return bool(re.search(r'\b(?:detached|free[- ]?standing|near (?:the )?walls?|set back|separate from (?:the )?walls?)\b',text,re.I))


def direction(project):
    from studio_materials import analyze_references
    if project.get('engine','Source 2') != 'Source 2':
        raise ValueError('Environment generation currently requires Source 2.')
    refs = analyze_references(project)
    art = project.get('art','')
    env = project.get('environment','Automatic')
    text = ' '.join([art,project.get('description',''),*(r['note'] for r in refs)])
    theme = theme_for(text, 'interior' if env=='Enclosed' else 'mountain')
    if env=='Void':
        theme = 'void'
    _, _, _, pattern, palette, beats = THEMES[theme]
    lighting = project.get('lighting','Automatic')
    if lighting=='Automatic':
        lighting = next((s for s in ['Night','Sunset','Neon','Studio'] if matches(text,s)), 'Night' if theme=='cavern' else 'Daylight')
    preset = dict(Night='night',Sunset='sunset',Neon='night',Studio='overcast').get(lighting,'day')
    if lighting=='Daylight' and env=='Enclosed' and project.get('lighting')=='Automatic':
        preset = 'indoor'
    colors = explicit_colors(art)
    roles, fixed = {}, set()
    for i,(role,default) in enumerate(zip(TARGET, palette.split())):
        target = TARGET[role]
        images = [r for r in refs if r['target']==target and r['colors']]
        if role=='light' and not images:
            images = [r for r in refs if r['target']=='Sky' and r['colors']]
        overall = not images
        images = images or [r for r in refs if r['target']=='Overall style' and r['colors']]
        ref = images[0] if images else None
        color = '#'+default
        if ref:
            choices = ref['colors']
            index = i if overall else int(role in ('trim','accent'))
            color = choices[index%len(choices)]
            note = explicit_colors(ref['note'])
            color = note.get(role,note.get('ride',color))
        if lighting=='Neon' and not ref and role=='accent':
            color = '#42f4ff'
        finish = dict(light='glow',accent='glow' if lighting=='Neon' or theme=='cavern' else 'plain',
                      trim='timber' if pattern in ('tile','timber') else 'panel',
                      structure='stone' if pattern=='tile' else pattern,ground='stone',foliage='foliage')
        surface = finish.get(role,pattern)
        for clause in re.split(r'[,;.]|\band\b',art):
            if matches(clause,ROLE[role]):
                requested = next((k for k,v in FINISH.items() if matches(clause,v)),None)
                if requested:
                    surface = requested
                    fixed.add(role)
        if ref and not overall and role not in ('accent','trim'):
            surface = next((k for k,v in FINISH.items() if matches(ref['note'],v)),surface)
        roles[role] = dict(color=colors.get(role,color),pattern=surface,
                           reference=ref['index'] if ref else None)
    chunks = [s.strip() for s in re.split(r'\bthen\b|→|->',art,flags=re.I) if s.strip()]
    if len(chunks)>64:
        raise ValueError('Use up to 64 scenes.')
    if len(chunks)<2:
        chunks = beats
    objects = [r for r in refs if r['target']=='Objects']
    scenes = []
    for i,beat in enumerate(chunks):
        local = theme_for(beat,theme) if chunks!=beats and env!='Void' else theme
        _,form,kind,*_ = THEMES[local]
        if detached(text if chunks==beats else beat):
            form='grotto' if local in ('cavern','mountain','void') else 'arcade'
        if chunks==beats and i==2:
            kind = 'tower'
        ref = objects[i%len(objects)] if objects else {}
        kind = next((k for k,v in OBJECTS.items() if matches(ref.get('note','')+' '+(beat if chunks!=beats else art),v)),kind)
        enclosed = env=='Enclosed' or (env=='Automatic' and local=='interior') or (
            env=='Mixed indoor and outdoor' and i%2==1)
        profile = ref.get('profile') if matches(ref.get('note',''),'silhouette cutout') else None
        aliases = {}
        if local!=theme:
            # Keep edge cues consistent. Let the underlying material change.
            local_pattern, local_colors = THEMES[local][3:5]
            for j,role in enumerate(('ride','structure')):
                spec = roles[role].copy()
                if spec['reference'] is None:
                    if role not in colors:
                        spec['color']='#'+local_colors.split()[j]
                    if role not in fixed:
                        spec['pattern']='stone' if j and local_pattern=='tile' else local_pattern
                if spec!=roles[role]:
                    aliases[role]=local+'_'+role
                    roles[aliases[role]]=spec
        if ref.get('colors'):
            name='object_'+str(ref['index'])
            roles[name]=dict(color=ref['colors'][0],pattern='plain',reference=ref['index'])
            aliases['object']=name
        scenes.append(dict(title=beat,theme=local,form=form,aliases=aliases,landmark='silhouette' if profile else kind,
                           enclosed=enclosed,profile=profile,aspect=1 if profile else ref.get('aspect',1),
                           reference=ref.get('index')))
    warnings = [f"Missing pixels for {r['name']}" for r in refs if r.get('missing')]
    if len(scenes)>8:
        warnings.append('Only the first eight scenes have cutaway samples.')
    for r in objects:
        if matches(r['note'],'silhouette cutout') and not r.get('profile'):
            warnings.append(f"{r['name']} needs a connected transparent cutout. Using a preset object.")
    for target in sorted(set(TARGET.values()) | {'Overall style','Sky'}):
        if sum(r['target']==target for r in refs)>1 and target!='Objects':
            warnings.append(f'{target} uses the first available image for materials.')
    if roles['ride']['color']==roles['accent']['color']:
        warnings.append('The edge and riding surface have identical colors.')
    return dict(theme=theme, environment=env, lighting=preset, roles=roles, scenes=scenes,
                references=refs,warnings=warnings,art=art)


def scene_for(look, index, count, notes=''):
    scenes = look['scenes']
    scene = scenes[round(index*(len(scenes)-1)/max(1,count-1))].copy()
    if notes:
        local = theme_for(notes,None)
        if local:
            _,form,kind,*_ = THEMES[local]
            scene.update(theme=local,form=form,landmark=kind,
                         aliases=next((s['aliases'] for s in scenes if s['theme']==local),{}))
        if matches(notes,'wall buttress'):
            scene['form']='wall'
        if detached(notes):
            scene['form']='grotto' if scene['theme'] in ('cavern','mountain','void') else 'arcade'
        scene['landmark']=next((k for k,v in OBJECTS.items() if matches(notes,v)),scene['landmark'])
        scene['notes']=notes
    return scene
