"""Author the supplemental 2-6 frontal-line exercise from one set of coordinates."""
from hashlib import sha256
from math import cos, pi, sin, sqrt
from pathlib import Path
import shutil
import sys

from build_points_extra import APP, ROOT, GUIDE, INK, entity, label, line, write
from course_construction import ordered_frames, pose, projection, third_projection

TASK = 'line-frontal-2-6'
SCENE = 'line_frontal_2_6'
TITLE = '2-6 作正平线的三面投影'
PROBLEM = '作正平线 AB 的三面投影。\nAB = 20 mm，α = 45°。\nB 在 A 右侧。'
ORIGINAL = '已知点 A，作正平线 AB 的三面投影，使 AB = 20 mm，α = 45°（点 B 在点 A 的右侧）。'
SOURCE = ROOT / '学习资料/补充题/正平线2-6/原始照片.jpg'
IMAGE = 'assets/course_sources/line-frontal-2-6-clean.png'
A = [32, 12, 17.5]
D = 20 / sqrt(2)
UP = [A[0] - D, A[1], A[2] + D]
DOWN = [A[0] - D, A[1], A[2] - D]
TOP, FRONT, SIDE = 'top', 'front', 'side'
AXES = [[[-38, 0], [29, 0]], [[0, -38], [0, 33]]]
AXIS_NAMES = [('X', [-41, 0]), ('Z', [.2, -38]), ('O', [.4, -.8]),
              ('Y_W', [28, -.5]), ('Y_H', [.4, 34])]
GIVEN = [projection(A, FRONT), projection(A, TOP)]
LOWER = '286990'


def author():
    parts, groups = {}, []

    def add(key, **kwargs):
        parts[key] = entity(**kwargs)
        return key

    def stroke(key, *points, guide=False, ink=None, visible=False):
        return add(key, paths=[line(list(points), 'dashed' if guide else 'solid', 1.5 if guide else 2)],
                   visible=visible, ink=ink or (GUIDE if guide else INK))

    def dot(key, xy, text='', offset=(.5, -.8), ink=INK, visible=False):
        x, y = xy
        return add(key, dots=[xy], labels=[label(text, [x + offset[0], y + offset[1]])] if text else [],
                   visible=visible, hollow=visible, ink=ink)

    a_f, a_t, a_s = (projection(A, v) for v in (FRONT, TOP, SIDE))
    b_f, b_t, b_s = (projection(UP, v) for v in (FRONT, TOP, SIDE))
    c_f, c_s = (projection(DOWN, v) for v in (FRONT, SIDE))
    add('axes', paths=[line(p) for p in AXES], visible=True,
        labels=[label(n, p) for n, p in AXIS_NAMES])
    stroke('given_align', *GIVEN, visible=True)
    dot('given_front', a_f, 'a′', (-5, -.8), visible=True)
    dot('given_top', a_t, 'a', (-4, -.5), visible=True)

    size = 39
    quads = {'V': [[0, 0, 0], [size, 0, 0], [size, 0, size], [0, 0, size]],
             'W': [[0, 0, 0], [0, size, 0], [0, size, size], [0, 0, size]],
             'H': [[0, 0, 0], [size, 0, 0], [size, size, 0], [0, size, 0]]}
    plane_names = {'V': ([31, 0, 33], [0, 0, 0]), 'W': ([0, 31, 33], [0, 90, 0]),
                   'H': ([31, 31, 0], [-90, 0, 0])}
    for k, q in quads.items():
        at, rotation = plane_names[k]
        add('plane_' + k, visible=True, color='7c98a9', opacity=.14,
            triangles=[q[i] for i in (0, 1, 2, 0, 2, 3)], world=[line(q + [q[0]])],
            world_labels=[{'text': k, 'at': at, 'rotation': rotation}])
    origin = [0, 0, 0]
    add('space_axes', visible=True, color='c1d1db',
        world=[line([origin, p]) for p in ([size, 0, 0], [0, size, 0], [0, 0, size])],
        world_labels=[{'text': n, 'at': p} for n, p in
                      [('X', [41, 0, 0]), ('Y', [0, 41, 0]), ('Z', [0, 0, 41])]])
    add('space_a', visible=True, color='f3ac55', world_dots=[A],
        world_labels=[{'text': 'A', 'at': [A[0] + 1, A[1], A[2] + 3]}])
    for key, p, name, color in [('up', UP, 'B₁', 'f3ac55'), ('down', DOWN, 'B₂', '8fc4e5')]:
        add('space_' + key, color=color, world=[line([A, p])], world_dots=[p],
            world_labels=[{'text': name, 'at': [p[0], p[1], p[2] + 2]}])
    for view, feet in [(FRONT, [[p[0], 0, p[2]] for p in (A, UP)]),
                       (TOP, [[p[0], p[1], 0] for p in (A, UP)]),
                       (SIDE, [[0, p[1], p[2]] for p in (A, UP)])]:
        add('world_' + view, color='8fc4d6', world=[line([p, f]) for p, f in zip((A, UP), feet)]+[line(feet)])

    stroke('reference', a_f, [a_f[0] + 19, a_f[1]], guide=True)
    for key, sign, end, ink in [('up', -1, b_f, INK), ('down', 1, c_f, LOWER)]:
        radius = 6
        arc = [[a_f[0] + radius * cos(i * pi / 48), a_f[1] + sign * radius * sin(i * pi / 48)]
               for i in range(13)]
        add('angle_' + key, paths=[line(arc, width=1.5)], ink=GUIDE,
            labels=[label('45°', [a_f[0] + 7, a_f[1] + sign * 2 + (2 if sign == 1 else -.1)], 17)])
        stroke('front_' + key, a_f, end, ink=ink)
    dot('b_front', b_f, 'b₁′')
    dot('c_front', c_f, 'b₂′', ink=LOWER)
    add('true_length', labels=[label('20 mm', [-29.5, -23.5], 17) | {'rotation': -pi / 4}], ink=GUIDE)
    stroke('top_level', a_t, [b_t[0] + 5, a_t[1]], guide=True)
    stroke('b_drop', b_f, b_t, guide=True)
    stroke('c_drop', c_f, b_t, guide=True)
    dot('b_top', b_t, 'b₁', (.4, 4.2))
    dot('both_top', b_t, 'b₁ (b₂)', (.4, 4.2))
    stroke('top_result', a_t, b_t)

    _, _, a_route = third_projection({FRONT: a_f, TOP: a_t})
    _, _, b_route = third_projection({FRONT: b_f, TOP: b_t})
    _, _, c_route = third_projection({FRONT: c_f, TOP: b_t})
    stroke('miter', [0, 0], [26, 26], guide=True)
    stroke('depth', *a_route['depth'], guide=True)
    stroke('side_vertical', *b_route['turn'], guide=True)
    stroke('side_extension', a_s, [a_s[0], c_s[1] + 1.4], guide=True)
    for key, route in [('a', a_route), ('b', b_route), ('c', c_route)]:
        stroke(key + '_level', *route['height'], guide=True)
    dot('a_side', a_s, 'a″')
    dot('b_side', b_s, 'b₁″')
    dot('c_side', c_s, 'b₂″', (.5, -1.0), LOWER)
    stroke('side_up', a_s, b_s)
    stroke('side_down', a_s, c_s, ink=LOWER)

    initial = {'scene': SCENE, 'parts': {key: pose(e['initial']) for key, e in parts.items()}}

    def section(key, title):
        groups.append({'id': key, 'title': title, 'scene': SCENE, 'beats': []})

    def beat(key, text, show=(), hide=(), anchor=None, kind='normal', highlight=True):
        targets = list(show if anchor is None else anchor)
        action = {}
        if show or hide:
            action = {'parts': {k: pose() for k in show} | {k: pose(0) for k in hide},
                      'duration': max(1., len(show) * .64)}
        if show:
            action['keyframes'] = ordered_frames(show)
        groups[-1]['beats'].append({'id': f'{TASK}:{key}', 'text': text, 'scene': SCENE, 'kind': kind,
                                    'anchor': targets, 'focus': targets if highlight else [], 'action': action,
                                    'camera': {'yaw': 2.35, 'pitch': .48}})

    section('front', '正面投影')
    beat('given', PROBLEM, anchor=['given_front'], kind='problem')
    beat('reference', '正平线平行 V 面。正面图可直接画实长和 α；先过 a′ 向右画水平参考线。',
         ['reference'])
    beat('front-up', '从 a′ 向右上画 45°，量 20 mm，定出 b₁′。',
         ['angle_up', 'front_up', 'b_front', 'true_length', 'space_up', 'world_front'], anchor=['front_up', 'angle_up'])
    section('top', '水平投影')
    beat('top-level', 'A、B 到 V 面等距，过 a 画平行于 X 轴的线。',
         ['top_level'], ['world_front'])
    beat('top-drop', '从 b₁′ 向下对正，交点就是 b₁。', ['b_drop', 'b_top'])
    beat('top-result', '连 a、b₁。', ['top_result', 'world_top'], ['top_level', 'b_drop'], anchor=['top_result'])
    section('side', '侧面投影')
    beat('turn', '过 a 水平向右画线，与 45° 转向线相交。', ['miter', 'depth'], ['world_top'], anchor=['depth'])
    beat('side-vertical', '从转向线的交点向上引竖线。', ['side_vertical'])
    beat('side-a', '从 a′ 向右引等高线，交竖线得 a″。', ['a_level', 'a_side'])
    beat('side-b', '从 b₁′ 向右引等高线，交同一条竖线得 b₁″。', ['b_level', 'b_side'])
    beat('side-result', '连 a″、b₁″。', ['side_up', 'world_side'],
         ['miter', 'depth', 'side_vertical', 'a_level', 'b_level'], anchor=['side_up'])
    section('lower', '右下方的另一解')
    beat('front-down', 'B 只限定在右侧。向右下画 45°，同样量 20 mm，得到 b₂′。',
         ['angle_down', 'front_down', 'c_front', 'space_down'], ['world_side'], anchor=['front_down', 'angle_down'])
    beat('top-shared', '从 b₂′ 向下对正，b₂ 与 b₁ 重合。', ['c_drop', 'both_top'], ['b_top'], anchor=['c_drop'])
    beat('side-down', '从 a″ 向下延长，与 b₂′ 的等高线相交，得到 b₂″。',
         ['side_extension', 'c_level', 'c_side'], ['c_drop'], anchor=['c_level', 'c_side'])
    beat('finish', '连 a″、b₂″。两条正平线共用同一条水平投影。', ['side_down'],
         ['side_extension', 'c_level', 'reference', 'angle_up', 'angle_down', 'true_length'], anchor=['side_down'], highlight=False)

    scene = {'id': SCENE, 'views': ['front'], 'layout': 'dual', 'entities': parts,
             'source_questions': [], 'constraints': [],
             'provenance': {'kind': 'user_supplied_supplement', 'note': '已知 A 的位置按印刷图比例重绘；AB 实长与 α 采用原题条件。'},
             'parameters': {'points': {'A': A, 'B1': UP, 'B2': DOWN}, 'length_mm': 20, 'alpha_deg': 45}}
    lesson = {'initial': initial, 'groups': groups, 'characters_per_second': 16, 'busy_policy': 'finish'}
    return scene, lesson


def clean_question():
    """Draw the printed givens only; reuse no photo pixels."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new('RGB', (1800, 1540), 'white')
    draw = ImageDraw.Draw(image)
    font_path = str(APP / 'assets/fonts/msyh.ttc')
    font = ImageFont.truetype(font_path, 46)
    subscript = ImageFont.truetype(font_path, 30)
    color = '#' + INK
    draw.multiline_text((100, 62), '2-6  已知点 A，作正平线 AB 的三面投影，\n使 AB = 20 mm，α = 45°（点 B 在点 A 的右侧）。',
                        font=font, fill=color, spacing=18)

    def at(p):
        return (965 + p[0] * 16, 900 + p[1] * 16)

    for path in [*AXES, GIVEN]:
        draw.line([at(p) for p in path], fill=color, width=3)
    for value, p in AXIS_NAMES:
        x, y = at(p)
        if value.startswith('Y_'):
            draw.text((x, y - 27), 'Y', font=font, fill=color)
            draw.text((x + font.getlength('Y'), y - 8), value[-1], font=subscript, fill=color)
        else:
            draw.text((x, y - 35), value, font=font, fill=color)
    for value, p in zip(('a′', 'a'), GIVEN):
        x, y = at(p)
        draw.ellipse((x-8, y-8, x+8, y+8), fill='white', outline=color, width=3)
        draw.text((x-58, y-40), value, font=font, fill=color)
    image.save(APP / IMAGE)


def build(include_workbook=True):
    scene, lesson = author()
    path = 'assets/course_scenes/' + SCENE + '.json'
    write(APP / path, scene)
    metadata = {'kind': 'user_supplied_supplement', 'number': '2-6', 'original_statement': ORIGINAL,
                'scale_basis': 'A 的三个面距原题未标注，按题图比例取教学坐标；AB 使用题给 20 mm。',
                'excluded_handwriting': ['题号旁的勾', '铅笔作图痕迹及答案标记']}
    if SOURCE.exists():
        metadata.update(original_photo=SOURCE.relative_to(ROOT).as_posix(), sha256=sha256(SOURCE.read_bytes()).hexdigest())
    write(APP / '模型/line_questions.json', {'schema_version': 1, 'id': 'line', 'scenes': {SCENE: path},
          'sources': {TASK: metadata}, 'tasks': [{'id': TASK, 'title': TITLE, 'source_image': IMAGE,
                                                'source_statement': ORIGINAL, 'lesson': lesson}]})
    clean_question()
    if include_workbook:
        from build_workbook import build as supplement
        supplement('line')
    print('Supplemental frontal-line exercise:', sum(len(g['beats']) for g in lesson['groups']), 'beats')


if __name__ == '__main__':
    if '--source' in sys.argv:
        photo = Path(sys.argv[sys.argv.index('--source') + 1])
        if SOURCE.exists() and SOURCE.read_bytes() != photo.read_bytes():
            raise SystemExit('Existing source photo differs; preserve it for review.')
        if not SOURCE.exists():
            SOURCE.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(photo, SOURCE)
    build()
