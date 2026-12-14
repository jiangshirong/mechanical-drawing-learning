"""Author the user's 2-2 point-projection exercise from shared coordinates."""
from copy import deepcopy
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import shutil
import sys

from course_construction import ordered_frames, pose, projection, third_projection

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / '机械制图学习'
TASK = 'points-two-views-2-2'
ORTHO = 'points_two_views_2_2'
AXON = 'points_two_views_2_2_axon'
POINTS = {'A': [44, 48, 40], 'B': [20, 0, 27], 'C': [0, 22, 18], 'D': [0, 29, 0]}
KNOWN = {'A': ['front', 'side'], 'B': ['front', 'top'], 'C': ['front', 'side'], 'D': ['top', 'side']}
SOURCE = ROOT / '学习资料/补充题/点的投影2-2/原始照片.jpg'
SOURCE_IMAGE = 'assets/course_sources/points-two-views-2-2-clean.png'
STATEMENT = '已知各点的两面投影，画出它们的第三投影和直观图。'
INK = '263747'
GUIDE = 'b9672d'
YAW = 2.35


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf8')


def axon(p):
    x, y, z = p
    return [(y - x) * sqrt(3) / 2, (x + y) / 2 - z]


def name(key, view):
    return key.lower() + {'front': '′', 'top': '', 'side': '″'}[view]


def entity(paths=(), dots=(), labels=(), visible=False, ink=INK, **extra):
    return {'world': [], 'paths': {'front': list(paths)} if paths else {},
            'dots': {'front': list(dots)} if dots else {}, 'labels': list(labels),
            'initial': int(visible), 'color': 'dfaa63', 'ink': ink, **extra}


def line(points, style='solid', width=1.3):
    return {'points': points, 'style': style, 'width': width}


def label(text, at, size=20):
    return {'text': text, 'at': at, 'view': 'front', 'size': size, 'fixed': True, 'background': False}


def dot(key, view, visible=False, offset=(-7, -2), **extra):
    p = projection(POINTS[key], view)
    return entity(dots=[p], labels=[label(name(key, view), [p[0] + offset[0], p[1] + offset[1]])],
                  visible=visible, **extra)


def spatial():
    entities = {}
    extent = 62
    quads = {
        'V': [[0, 0, 0], [extent, 0, 0], [extent, 0, extent], [0, 0, extent]],
        'W': [[0, 0, 0], [0, extent, 0], [0, extent, extent], [0, 0, extent]],
        'H': [[0, 0, 0], [extent, 0, 0], [extent, extent, 0], [0, extent, 0]],
    }
    for plane, q in quads.items():
        at, rotation = {'V': ([48, 0, 53], [0, 0, 0]), 'W': ([0, 48, 53], [0, 90, 0]),
                        'H': ([48, 48, 0], [-90, 0, 0])}[plane]
        entities['plane_' + plane] = entity(visible=True, color='7c98a9', opacity=.14,
            triangles=[q[0], q[1], q[2], q[0], q[2], q[3]],
            world=[line(q + [q[0]])], world_labels=[{'text': plane, 'at': at, 'rotation': rotation}])
    axes = [[[0, 0, 0], [extent, 0, 0]], [[0, 0, 0], [0, extent, 0]], [[0, 0, 0], [0, 0, extent]]]
    entities['space_axes'] = entity(visible=True, color='c1d1db',
        world=[line(p) for p in axes],
        world_labels=[{'text': n, 'at': p} for n, p in [('O', [0, -3, 0]), ('X', [65, 0, 0]),
                                                                    ('Y', [0, 65, 0]), ('Z', [0, 0, 65])]])
    for key, p in POINTS.items():
        entities['space_' + key] = entity(color='f3ac55', world_dots=[p],
            world_labels=[{'text': key, 'at': [p[0] + 2, p[1], p[2] + 3]}])
        feet = {'front': [p[0], 0, p[2]], 'top': [p[0], p[1], 0], 'side': [0, p[1], p[2]]}
        for view in KNOWN[key]:
            foot = feet[view]
            entities[f'foot_{key}_{view}'] = entity(color='8fc4d6', world_dots=[foot],
                world_labels=[{'text': name(key, view), 'at': [foot[0] + 1, foot[1], foot[2] + 3]}])
        entities['rays_' + key] = entity(color='db9952', world=[line([feet[v], p]) for v in KNOWN[key]])
    return entities


def ortho_scene():
    entities = spatial()
    entities['axes'] = entity(paths=[line([[-54, 0], [54, 0]]), line([[0, -51], [0, 54]]),
                                      line([[0, 0], [51, 51]])], visible=True,
        labels=[label('X', [-59, 3]), label('Y_W', [54, 3]), label('Y_H', [0, 58]),
                label('Z', [-1, -53]), label('O', [1, -1])])
    for key, views in KNOWN.items():
        for view in views:
            offset = (-10, -2) if (key, view) in [('C', 'front'), ('D', 'top'), ('B', 'top')] else (-7, -2)
            if view == 'side':
                offset = (2, -2)
            entities[f'given_{key}_{view}'] = dot(key, view, True, offset=offset, hollow=True)
        missing = next(v for v in ('front', 'top', 'side') if v not in views)
        offset = {'A': (-5, 5), 'B': (2, -1), 'C': (-7, -1), 'D': (-14, 6)}[key]
        entities['answer_' + key] = dot(key, missing, offset=offset, ink=GUIDE)
    entities['known_correspondence'] = entity(visible=True, paths=[
        line([projection(POINTS['A'], 'front'), projection(POINTS['A'], 'side')]),
        line([projection(POINTS['B'], 'front'), projection(POINTS['B'], 'top')]),
        line([projection(POINTS['C'], 'front'), projection(POINTS['C'], 'side')]),
    ])
    guide_roles = {'A': {'turn': 'turn', 'depth': 'depth', 'align': 'align'},
                   'B': {'height': 'height'}, 'C': {'drop': 'turn', 'depth': 'depth'},
                   'D': {'align': 'align', 'height': 'height'}}
    paths = {}
    for key, roles in guide_roles.items():
        _, _, strokes = third_projection({view: projection(POINTS[key], view) for view in KNOWN[key]})
        paths.update({f'{key}_{name}': strokes[role] for name, role in roles.items()})
    for key, points in paths.items():
        entities['guide_' + key] = entity(paths=[line(points, 'dashed')], ink=GUIDE)
    return {'id': ORTHO, 'views': ['front'], 'layout': 'dual', 'entities': entities,
            'parameters': {'points_teaching_units': POINTS, 'known_projections': KNOWN,
                           'scale_basis': '按用户照片的印刷位置比例重绘，无题给尺寸；数值仅用于教学构造'}}


def axon_scene():
    entities = spatial()
    for key, e in ortho_scene()['entities'].items():
        if not (e['paths'] or e.get('dots') or e['labels']):
            continue
        if key.startswith('guide_'):
            continue
        e = deepcopy(e)
        e['initial'] = 1
        entities['reference_' + key] = e
    e = 62
    origin = axon([0, 0, 0])
    x, y, z = axon([e, 0, 0]), axon([0, e, 0]), axon([0, 0, e])
    xz, yz, xy = axon([e, 0, e]), axon([0, e, e]), axon([e, e, 0])
    entities['axon_axes'] = entity(visible=True, paths=[line([origin, x]), line([origin, y]), line([origin, z]),
        line([x, xz, z, yz, y, xy, x])],
        labels=[label(n, p) for n, p in [('O', [-7, 3]), ('X', [x[0] - 5, x[1] + 5]),
            ('Y', [y[0] + 1, y[1] + 5]), ('Z', [-1, z[1] - 1]),
            ('V', [-40, -15]), ('W', [40, -15]), ('H', [-1, 50])]])
    for key, p in POINTS.items():
        x, y, z = p
        routes = [[[0, 0, 0], [x, 0, 0]], [[x, 0, 0], [x, y, 0]], [[x, y, 0], p]]
        if key == 'B':
            routes = [[[0, 0, 0], [x, 0, 0]], [[x, 0, 0], p]]
        elif key == 'C':
            routes = [[[0, 0, 0], [0, y, 0]], [[0, y, 0], p]]
        elif key == 'D':
            routes = [[[0, 0, 0], p]]
        for i, route in enumerate(routes):
            entities[f'route_{key}_{i}'] = entity(paths=[line([axon(v) for v in route], 'dashed')], ink=GUIDE)
        measures = {
            'A': [[[0, 0], [-x, 0]], [[0, -z], [y, -z]], [[-x, 0], [-x, -z]]],
            'B': [[[0, 0], [-x, 0]], [[-x, 0], [-x, -z]]],
            'C': [[[0, -z], [y, -z]], [[0, 0], [0, -z]]],
            'D': [[[0, 0], [0, y]]],
        }[key]
        for i, points in enumerate(measures):
            entities[f'measure_{key}_{i}'] = entity(paths=[line(points)], ink=GUIDE)
        position = axon(p)
        offset = [3, 10] if key == 'A' else [2, -1]
        entities['axon_' + key] = entity(dots=[position], labels=[label(key, [position[0] + offset[0], position[1] + offset[1]])])
    for key, e in entities.items():
        if not (key == 'axon_axes' or key.startswith(('route_', 'axon_'))):
            continue
        if 'front' in e['paths']:
            e['paths']['left'] = e['paths'].pop('front')
        if 'front' in e['dots']:
            e['dots']['left'] = e['dots'].pop('front')
        for note in e['labels']:
            note['view'] = 'left'
    return {'id': AXON, 'views': ['front', 'left'], 'independent_views': ['left'],
            'view_layout': {'front': [0, 0, .47, 1], 'left': [.51, 0, .49, 1]},
            'view_titles': {'front': '三面投影', 'left': '直观图'},
            'layout': 'paper', 'entities': entities,
            'parameters': {'points_teaching_units': POINTS, 'axonometry': '等轴测示意，轴间角120度'}}


def lesson(scenes):
    groups = []
    scene = ORTHO
    parts = {key: pose(e['initial']) for key, e in scenes[scene]['entities'].items()}

    def group(id, title):
        groups.append({'id': id, 'title': title, 'scene': scene, 'beats': []})

    def beat(id, text, show=(), hide=(), kind='normal', sequence=False):
        action = {}
        if show or hide:
            action = {'parts': {key: pose() for key in show}, 'duration': max(1.1, len(show) * .9)}
            action['parts'].update({key: pose(0) for key in hide})
            if sequence:
                action['keyframes'] = ordered_frames(show, lead=.03)
            elif show:
                action['keyframes'] = [{'at': .01, 'parts': {key: pose(1, 0) for key in show}}]
        b = {'id': TASK + ':' + id, 'text': text, 'scene': scene, 'kind': kind,
             'anchor': list(show), 'focus': list(show), 'action': action, 'camera': {'yaw': YAW, 'pitch': .48}}
        groups[-1]['beats'].append(b)
        return b

    group('a', 'A 的水平投影')
    b = beat('given', '补各点的第三投影，并画直观图。', kind='problem')
    b['setup'] = {'scene': scene, 'parts': deepcopy(parts)}
    beat('a-known', 'a′ 给出左右和高度，a″ 给出前后位置。',
         ['foot_A_front', 'foot_A_side'])
    beat('a-turn', '从 a″ 向下引到 45° 线。', ['guide_A_turn'])
    beat('a-depth', '从交点水平向左引线。', ['guide_A_depth'])
    beat('a-align', '从 a′ 向下对正，与横线相交。', ['guide_A_align'])
    beat('a-answer', '交点就是水平投影 a。', ['answer_A'])
    beat('a-rays', '从两已知投影垂直各自的投影面，交点就是 A。', ['rays_A', 'space_A'], sequence=True)
    beat('a-clean', '保留 a，擦去辅助线。', hide=['guide_A_turn', 'guide_A_depth', 'guide_A_align', 'rays_A',
                                                'foot_A_front', 'foot_A_side'])

    group('b', 'B 在 V 面上')
    beat('b-known', 'b 在 X 轴上，说明 B 在 V 面内。', ['foot_B_front', 'foot_B_top'])
    beat('b-height', 'B 距 V 为零，b″ 在 Z 轴上。由 b′ 水平引线。', ['guide_B_height'])
    beat('b-answer', '与 Z 轴的交点就是 b″。', ['answer_B', 'space_B'])
    beat('b-clean', '保留 b″。', hide=['guide_B_height', 'foot_B_front', 'foot_B_top'])

    group('c', 'C 在 W 面上')
    beat('c-known', 'c′ 在 Z 轴上，说明 C 在 W 面内。', ['foot_C_front', 'foot_C_side'])
    beat('c-turn', '从 c″ 向下引到 45° 线，再水平引向 Y_H 轴。',
         ['guide_C_drop', 'guide_C_depth'], sequence=True)
    beat('c-answer', '与 Y_H 轴的交点就是 c。', ['answer_C', 'space_C'])
    beat('c-clean', '保留 c。', hide=['guide_C_drop', 'guide_C_depth', 'foot_C_front', 'foot_C_side'])

    group('d', 'D 在 Y 轴上')
    beat('d-known', 'd 在 Y_H 轴上，d″ 在 Y_W 轴上。D 就在 Y 轴上。',
         ['foot_D_top', 'foot_D_side'])
    beat('d-align', '由 d 向上对正，由 d″ 向左对高。', ['guide_D_align', 'guide_D_height'], sequence=True)
    beat('d-answer', '两线交于 O，d′ 与 O 重合。', ['answer_D', 'space_D'])
    beat('d-clean', '四点的第三投影都已补齐。', hide=['guide_D_align', 'guide_D_height', 'foot_D_top', 'foot_D_side'])

    scene = AXON
    group('axon', '画直观图')
    b = beat('axon-start', '从左图取距离，沿直观图的 X、Y、Z 方向作图。')
    setup = {key: pose(e['initial']) for key, e in scenes[scene]['entities'].items()}
    for key in POINTS:
        setup['space_' + key] = pose()
    b['setup'] = {'scene': scene, 'parts': setup}
    for key in POINTS:
        routes = [k for k in scenes[scene]['entities'] if k.startswith('route_' + key + '_')]
        texts = {
            'A': ['沿 X 方向取 O 到 a′ 的左右距离。', '平行 Y 轴，取 a″ 到 Z 轴的前后距离。',
                  '平行 Z 轴，取 a′ 到 X 轴的高度。'],
            'B': ['沿 X 方向取 O 到 b 的距离。', '前后距离为零，直接在 V 面内向上取 b′ 的高度。'],
            'C': ['左右距离为零，沿 Y 方向取 O 到 c 的距离。', '在 W 面内向上取 c′ 的高度。'],
            'D': ['D 在 Y 轴上，取 O 到 d 的距离。'],
        }[key]
        for i, (route, text) in enumerate(zip(routes, texts, strict=True)):
            beat(f'axon-{key.lower()}-{i}', text, [f'measure_{key}_{i}', route], sequence=True)
        beat('axon-' + key.lower(), '标出 ' + key + '。', ['axon_' + key])
        hide = routes + [f'measure_{key}_{i}' for i in range(len(routes))]
        beat('axon-' + key.lower() + '-clean', '擦去辅助线。', hide=hide)
    beat('complete', 'A 在空间中，B 在 V 面上，C 在 W 面上，D 在 Y 轴上。')
    return {'id': TASK, 'characters_per_second': 16, 'punctuation_pause': .18, 'busy_policy': 'finish',
            'initial': {'scene': ORTHO, 'parts': parts}, 'groups': groups}


def clean_question():
    """Redraw only the printed mathematical objects, with no photographed pixels."""
    from PIL import Image, ImageDraw, ImageFont
    factor = 2
    image = Image.new('RGB', (1600 * factor, 900 * factor), '#ffffff')
    draw = ImageDraw.Draw(image)
    font_path = str(APP / 'assets/fonts/msyh.ttc')
    font = ImageFont.truetype(font_path, 27 * factor)
    heading = ImageFont.truetype(font_path, 30 * factor)
    subscript = ImageFont.truetype(font_path, 19 * factor)
    draw.text((55 * factor, 42 * factor), '2-2  ' + STATEMENT, font=heading, fill='#18232b')
    def path(points):
        draw.line([(round(x * factor), round(y * factor)) for x, y in points], fill='#263747', width=2 * factor)
    def text(value, p):
        if value in ('Y_H', 'Y_W'):
            draw.text((round(p[0] * factor), round(p[1] * factor)), 'Y', font=font, fill='#263747')
            draw.text((round(p[0] * factor + font.getlength('Y')), round((p[1] + 12) * factor)),
                      value[-1], font=subscript, fill='#263747')
            return
        draw.text((round(p[0] * factor), round(p[1] * factor)), value, font=font, fill='#263747')
    def at(p):
        return (400 + p[0] * 5, 450 + p[1] * 5)
    for points in ([[-54, 0], [54, 0]], [[0, -51], [0, 54]], [[0, 0], [51, 51]]):
        path([at(p) for p in points])
    for n, p in [('X', [-60, -3]), ('Y_W', [56, -3]), ('Y_H', [-1, 55]), ('O', [1, -7])]:
        text(n, at(p))
    for key in ('A', 'B', 'C'):
        views = KNOWN[key]
        path([at(projection(POINTS[key], v)) for v in views])
    for key, views in KNOWN.items():
        for view in views:
            p = at(projection(POINTS[key], view))
            radius = 5 * factor
            cx, cy = p[0] * factor, p[1] * factor
            draw.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill='white', outline='#263747', width=2 * factor)
            dx = -33 if (key, view) in [('C', 'front'), ('D', 'top'), ('B', 'top')] else (10 if view == 'side' else -12)
            text(name(key, view), [p[0] + dx, p[1] - 38])
    iso = axon_scene()['entities']['axon_axes']
    for p in iso['paths']['left']:
        path([(1180 + a[0] * 4.6, 490 + a[1] * 4.6) for a in p['points']])
    for lab in iso['labels']:
        text(lab['text'], (1180 + lab['at'][0] * 4.6, 470 + lab['at'][1] * 4.6))
    destination = APP / SOURCE_IMAGE
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination)


def build():
    scenes = {s['id']: s for s in (ortho_scene(), axon_scene())}
    for id, scene in scenes.items():
        scene.update(source_questions=[], constraints=[], provenance={
            'kind': 'user_supplied_supplement', 'units': 'teaching_units',
            'note': '用户补充题2-2，按印刷点位比例重绘，无题给尺寸；四点由同一组教学坐标生成。'})
        write(APP / 'assets/course_scenes' / (id + '.json'), scene)
    task = {'id': TASK, 'title': '2-2 补点的第三投影与直观图', 'source_image': SOURCE_IMAGE,
            'source_statement': STATEMENT, 'lesson': lesson(scenes)}
    metadata = {'kind': 'user_supplied_supplement', 'number': '2-2', 'original_statement': STATEMENT,
                'known_projections': KNOWN, 'teaching_points': POINTS,
                'scale_basis': '无题给尺寸，按照片中印刷点位比例重绘；教学坐标不是题给毫米尺寸',
                'excluded_handwriting': ['题号旁的勾', 'b′到Z轴的铅笔虚线及b″',
                                         'c″下引至45度线、转到Yh轴的铅笔虚线及c']}
    if SOURCE.exists():
        metadata.update(original_photo=str(SOURCE.relative_to(ROOT)).replace('\\', '/'),
                        sha256=sha256(SOURCE.read_bytes()).hexdigest())
    write(APP / '模型/points_questions.json', {'schema_version': 1, 'id': 'points',
          'scenes': {id: 'assets/course_scenes/' + id + '.json' for id in scenes},
          'sources': {TASK: metadata}, 'tasks': [task]})
    clean_question()
    print('Supplemental point exercise:', sum(len(g['beats']) for g in task['lesson']['groups']), 'beats')


if __name__ == '__main__':
    if '--source' in sys.argv:
        upload = Path(sys.argv[sys.argv.index('--source') + 1])
        SOURCE.parent.mkdir(parents=True, exist_ok=True)
        if SOURCE.exists() and SOURCE.read_bytes() != upload.read_bytes():
            raise SystemExit('Existing source photo differs; preserve it for review.')
        if not SOURCE.exists():
            shutil.copyfile(upload, SOURCE)
    build()
