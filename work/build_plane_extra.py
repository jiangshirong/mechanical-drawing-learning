"""Author the two supplemental plane exercises, with shared 2D/3D geometry."""
from hashlib import sha256
from pathlib import Path
import argparse
import shutil

from build_points_extra import APP, ROOT, GUIDE, INK, entity, label, line, write
from course_construction import ordered_frames, pose, projection

SCENES = 'assets/course_scenes/'
SUPPLEMENTS = '学习资料/补充题'
PLANES = '模型/plane_extra_questions.json'
FRONT, TOP = 'front', 'top'
BLUE = '2d6b91'


def mix(a, b, t):
    return [x + t * (y - x) for x, y in zip(a, b)]


def on_component(a, b, i, value):
    return mix(a, b, (value - a[i]) / (b[i] - a[i]))


def add_vector(a, b, c):
    return [x + z - y for x, y, z in zip(a, b, c)]


def parallel_hit(a, b, c, point, component):
    """Intersect AB with the line through point parallel to BC in one projection."""
    slope = (c[component] - b[component]) / (c[0] - b[0])
    t = (point[component] - a[component] + slope * (a[0] - point[0])) / (
        b[component] - a[component] - slope * (b[0] - a[0]))
    return mix(a, b, t)


class Exercise:
    def __init__(self, number, slug, title, statement, problem, points, yaw):
        self.number = number
        self.id = 'plane-' + slug + '-' + number
        self.scene = self.id.replace('-', '_')
        self.title = number + ' ' + title
        self.statement = statement
        self.problem = problem
        self.points = points
        self.parts = {}
        self.groups = []
        self.camera = {'yaw': yaw, 'pitch': .49}
        self.image = 'assets/course_sources/' + self.id + '-clean.png'
        self.photo = ROOT / SUPPLEMENTS / ('平面投影' + number) / '原始照片.jpg'
        self.stroke('axis', [[-max(p[0] for p in points.values())-12, 0], [0, 0]], visible=True, width=1.2)
        self.parts['axis']['labels'] = [label('X', [-max(p[0] for p in points.values())-14, 0]), label('O', [2, 0])]

    def add(self, key, **data):
        self.parts[key] = entity(**data)
        return key

    def stroke(self, key, points, *, guide=False, visible=False, width=None, ink=None):
        return self.add(key, paths=[line(points, 'dashed' if guide else 'solid', width or (1.65 if guide else 2.25))],
                        ink=ink or (GUIDE if guide else INK), visible=visible)

    def edge(self, key, a, b, view, **kw):
        return self.stroke(key, [projection(p, view) for p in (a, b)], **kw)

    def transfer(self, key, p, view=TOP, **kw):
        return self.edge_between(key, p, view, FRONT if view == TOP else TOP, **kw)

    def edge_between(self, key, p, source, dest, **kw):
        return self.stroke(key, [projection(p, source), projection(p, dest)], **kw)

    def dot(self, key, p, view, text, offset, *, visible=False, ink=INK):
        xy = projection(p, view)
        return self.add(key, dots=[xy], labels=[label(text, [xy[0]+offset[0], xy[1]+offset[1]])],
                        ink=ink, visible=visible)

    def guide_dot(self, key, p, view, name, offset):
        return self.dot(key, p, view, name, offset, ink=GUIDE)

    def givens(self, front, top, offsets, alignment='ABC'):
        for name in alignment:
            self.transfer('given_align_' + name, self.points[name], FRONT, visible=True, width=1.15, ink='83929a')
        for view, edges in [(FRONT, front), (TOP, top)]:
            for a, b in edges:
                self.edge('given_' + view + '_' + a + b, self.points[a], self.points[b], view, visible=True)
            for name in dict.fromkeys(''.join(edges)):
                suffix = '′' if view == FRONT else ''
                self.dot('given_' + view + '_' + name, self.points[name], view, name.lower()+suffix,
                         offsets[view][name], visible=True)

    def surface(self, order, tris, names, vertex_offsets):
        p = self.points
        path = [p[k] for k in order + order[0]]
        self.add('space_surface', triangles=[p[k] for k in tris], color='7eabc4', visible=True)
        self.add('space_edges', world=[line(path)], color='273e4d', visible=True)
        for k in order:
            at = [x + v for x, v in zip(p[k], vertex_offsets[k])]
            self.add('space_' + k, world_dots=[p[k]], world_labels=[{'text': k, 'at': at}],
                     color='f4bb6b' if k not in names else 'dcebf4', visible=k in names)

    def space_line(self, key, a, b):
        return self.add(key, world=[line([a, b])], color='ffc57c')

    def section(self, key, title):
        self.groups.append({'id': self.id+':'+key, 'title': title, 'scene': self.scene, 'beats': []})

    def beat(self, key, text, show=(), hide=(), anchor=None, kind='normal', highlight=True):
        targets = list(show if anchor is None else anchor)
        segments = [k for k in show if self.parts[k]['paths']]
        action = {}
        if show or hide:
            action = {'parts': {k: pose() for k in show} | {k: pose(0) for k in hide},
                      'duration': .95 * len(segments) + .30 if segments else .7}
        if show:
            action['keyframes'] = ordered_frames(show, draw=segments, hide_first=hide, lead=.01)
        self.groups[-1]['beats'].append({'id': self.id+':'+key, 'text': text, 'scene': self.scene, 'kind': kind,
                                       'anchor': targets, 'focus': targets if highlight else [], 'action': action,
                                       'camera': self.camera})

    def record(self):
        path = SCENES+self.scene+'.json'
        scale = getattr(self, 'scale', '坐标按题图比例重绘，原题未给图形尺寸。')
        givens = {k: pose() for k, e in self.parts.items() if e['initial']}
        write(APP / path, {'id': self.scene, 'views': [FRONT], 'layout': 'dual', 'entities': self.parts,
                           'source_questions': [], 'constraints': [], 'parameters': {'points': self.points},
                           'provenance': {'kind': 'user_supplied_supplement', 'note': scale}})
        task = {'id': self.id, 'title': self.title, 'source_image': self.image, 'source_statement': self.statement,
                'lesson': {'initial': {'scene': self.scene, 'parts': givens}, 'groups': self.groups,
                           'characters_per_second': 16, 'busy_policy': 'finish'}}
        source = {'number': self.number, 'original_statement': self.statement, 'scale_basis': scale,
                  'excluded_handwriting': ['题号旁的勾', '手写比例及辅助痕迹']}
        if self.photo.exists():
            source.update(original_photo=self.photo.relative_to(ROOT).as_posix(), sha256=sha256(self.photo.read_bytes()).hexdigest())
        self.clean_question()
        return path, task, source

    def clean_question(self):
        from PIL import Image, ImageDraw, ImageFont

        image = Image.new('RGB', (1900, 1550), 'white')
        draw = ImageDraw.Draw(image)
        font_path = str(APP / 'assets/fonts/msyh.ttc')
        font = ImageFont.truetype(font_path, 45)
        small = ImageFont.truetype(font_path, 39)
        draw.multiline_text((110, 75), self.number+'  '+self.statement, font=font, fill='#'+INK, spacing=16)
        visible = [e for e in self.parts.values() if e['initial']]
        paths = [path for e in visible for path in e['paths'].get(FRONT, [])]
        coords = [p for path in paths for p in path['points']]
        low, high = [min(p[0] for p in coords), min(p[1] for p in coords)], [max(p[0] for p in coords), max(p[1] for p in coords)]
        scale = min(1370/(high[0]-low[0]), 1000/(high[1]-low[1]))

        def at(p):
            return (950 + (p[0]-(low[0]+high[0])/2)*scale, 850 + (p[1]-(low[1]+high[1])/2)*scale)

        for e in visible:
            for path in e['paths'].get(FRONT, []):
                draw.line([at(p) for p in path['points']], fill='#'+e['ink'], width=4 if path['width']>2 else 2)
            for note in e['labels']:
                x, y = at(note['at'])
                draw.text((x, y), note['text'], font=small, fill='#'+INK, anchor='mm')
        image.save(APP / self.image)


def polygon():
    a, b, c = [68,20,12.4], [31,35,3.5], [8,27,13.9]
    # Solve each missing coordinate by the same construction used by the animation.
    m = parallel_hit(a, b, c, [8,8.3,0], 1)
    n = parallel_hit(a, b, c, [58.5,0,25], 2)
    d = on_component(m, add_vector(m, b, c), 0, 8)
    e = on_component(n, add_vector(n, b, c), 0, 58.5)
    q = Exercise('2-11', 'pentagon', '补全平面多边形的两面投影', '补全平面多边形的两面投影。',
                 '补全平面多边形的两面投影。', dict(zip('ABCDEMN', [a,b,c,d,e,m,n])), 2.35)
    q.givens(['AB','BC','AE'], ['AB','BC','CD'],
             {FRONT: {'A':(-3,.4),'B':(0,-3),'C':(3,-.5),'E':(-2.5,-2.7)},
              TOP: {'A':(-3,.1),'B':(-1.3,4.6),'C':(3,.8),'D':(3,.6)}}, alignment='AB')
    q.stroke('given_align_C', [projection(c, FRONT), projection(d, TOP)], visible=True, width=1.15, ink='83929a')
    q.surface('ABCDE', 'ABCACDADE', 'ABC', {'A':(2,0,3),'B':(0,2,4),'C':(-2,1,3),'D':(-2,-1,3),'E':(2,-1,3)})
    q.edge('d_parallel_h', d, m, TOP, guide=True)
    q.guide_dot('m_h', m, TOP, 'm', (.5,3.4))
    q.transfer('m_transfer', m, width=1.25, guide=True, ink=BLUE)
    q.guide_dot('m_v', m, FRONT, 'm′', (0,-2.9))
    q.edge('d_parallel_v', m, d, FRONT, guide=True)
    q.stroke('d_align', [projection(c, FRONT),projection(d, FRONT)], guide=True, ink=BLUE)
    q.dot('d_v', d, FRONT, 'd′', (2.9,-2.4))
    q.edge('n_extend_v', a, n, FRONT, guide=True)
    q.edge('e_parallel_v', e, n, FRONT, guide=True)
    q.guide_dot('n_v', n, FRONT, 'n′', (-2.8,-2.4))
    q.edge('n_extend_h', a, n, TOP, guide=True)
    q.transfer('n_transfer', n, FRONT, width=1.25, guide=True, ink=BLUE)
    q.guide_dot('n_h', n, TOP, 'n', (-3,.6))
    q.edge('e_parallel_h', n, e, TOP, guide=True)
    q.transfer('e_align', e, FRONT, guide=True, ink=BLUE)
    q.dot('e_h', e, TOP, 'e', (2.1,5.2))
    q.space_line('space_D_helper', m, d)
    q.space_line('space_E_helper', n, e)
    for name, first, second, view in [('cd_v',c,d,FRONT),('de_v',d,e,FRONT),('de_h',d,e,TOP),('ea_h',e,a,TOP)]:
        q.edge(name, first, second, view)
    q.section('d', '补 d′')
    q.beat('given', q.problem, kind='problem', anchor=['given_front_E','given_top_D'])
    q.beat('d-start', '已知 d，先补正面投影 d′。', anchor=['given_top_D'])
    q.beat('d-parallel', '过 d 作 bc 的平行线，交 ab 于 m。', ['d_parallel_h','m_h','space_D_helper'], anchor=['d_parallel_h','m_h','given_top_BC'])
    q.beat('m-transfer', '从 m 向上对正，在 a′b′ 上得到 m′。', ['m_transfer','m_v'])
    q.beat('d-front-parallel', '平行线的投影仍平行。过 m′ 作 b′c′ 的平行线。', ['d_parallel_v'], anchor=['d_parallel_v','given_front_BC'])
    q.beat('d-point', '把 d 的对应线向上延长，交平行线得 d′。', ['d_align','d_v','space_D'], anchor=['d_align','d_v'])
    q.section('e', '补 e')
    q.beat('e-start', '已知 e′，再补水平投影 e。', hide=['d_parallel_h','m_h','m_transfer','m_v','d_parallel_v','d_align','space_D_helper'], anchor=['given_front_E'])
    q.beat('e-parallel', '过 e′ 作 b′c′ 的平行线，把 a′b′ 向左延长，交于 n′。', ['e_parallel_v','n_extend_v','n_v','space_E_helper'], anchor=['e_parallel_v','n_extend_v'])
    q.beat('n-transfer', '延长 ab，从 n′ 向下对正，交延长线得 n。', ['n_extend_h','n_transfer','n_h'])
    q.beat('e-top-parallel', '过 n 作 bc 的平行线。', ['e_parallel_h'], anchor=['e_parallel_h','given_top_BC'])
    q.beat('e-point', '从 e′ 向下对正，交平行线得 e。', ['e_align','e_h','space_E'], anchor=['e_align','e_h'])
    q.section('edges', '补齐边线')
    q.beat('join-front', '擦去作图线。正面依次连 c′、d′、e′。', ['cd_v','de_v'],
           ['n_extend_v','e_parallel_v','n_v','n_extend_h','n_transfer','n_h','e_parallel_h','e_align','space_E_helper'], highlight=False)
    q.beat('join-top', '水平图依次连 d、e、a。', ['de_h','ea_h'], highlight=False)
    return q


def point():
    a, b, c = [55,3.5,7.5], [37,26,20.8], [6,13.8,5.6]
    m, n = on_component(a,b,2,15), on_component(b,c,2,15)
    k = on_component(m,n,1,20)
    q = Exercise('2-12', 'point-by-distances', '按两项面距取点',
                 '在相交两直线 AB、BC 所确定的平面内取一点 K，使其\n距 H 面 15 mm，距 V 面 20 mm。',
                 '求面内一点，距 H 面 15 mm、距 V 面 20 mm。\n画出它的正面、水平投影。',
                 dict(zip('ABCMNK', [a,b,c,m,n,k])), -.32)
    q.camera['pitch'] = .72
    q.scale = '题图无印刷尺寸或比例。按照片比例重绘，参考手写比例估计画图尺度；15 mm、20 mm 为原题给定，均按题设精确作图。'
    q.givens(['AB','BC'], ['AB','BC'],
             {FRONT: {'A':(-2.7,-1),'B':(1,-2.5),'C':(2.6,-.9)},
              TOP: {'A':(-2.7,1.5),'B':(-2.2,4.4),'C':(2.6,1.5)}})
    q.surface('ABC', 'ABC', 'ABC', {'A':(1,0,3.6),'B':(0,2,3.3),'C':(-2,0,3.5)})
    # The triangular patch shows the plane determined by the two given lines.
    q.parts['space_edges']['world'] = [line([a,b,c])]
    q.add('space_K', world_dots=[k], world_labels=[{'text':'K','at':[k[0],k[1],k[2]+3.5]}], color='f4bb6b')
    q.stroke('z_measure', [[-59.1,0],[-58,0],[-58,-15],[-56.9,-15]], guide=True, ink=BLUE)
    q.parts['z_measure']['labels'] = [label('15 mm', [-70,-7.5], 18)]
    q.stroke('z_level', [[-58,-15],projection(n,FRONT)], guide=True)
    q.guide_dot('m_v', m, FRONT, 'm′', (-1.9,-2.2))
    q.guide_dot('n_v', n, FRONT, 'n′', (2.1,-2.5))
    q.transfer('m_transfer', m, FRONT, guide=True, ink=BLUE)
    q.transfer('n_transfer', n, FRONT, guide=True, ink=BLUE)
    q.guide_dot('m_h', m, TOP, 'm', (-5,2.4))
    q.guide_dot('n_h', n, TOP, 'n', (2.2,2.4))
    q.edge('mn_h', m, n, TOP, guide=True)
    q.space_line('space_level', m, n)
    q.stroke('y_measure', [[-59.1,0],[-58,0],[-58,20],[-56.9,20]], guide=True, ink=BLUE)
    q.parts['y_measure']['labels'] = [label('20 mm', [-70,10], 18)]
    q.stroke('y_level', [[-58,20],projection(k,TOP)], guide=True)
    q.dot('k_h', k, TOP, 'k', (-4.5,-.9))
    q.transfer('k_transfer', k, TOP, guide=True, ink=BLUE)
    q.dot('k_v', k, FRONT, 'k′', (1,-2.4))
    q.section('height', '找距 H 面 15 mm 的线')
    q.beat('given', q.problem, kind='problem', anchor=['given_front_B'])
    q.beat('height-line', '在 X 轴上方 15 mm 处画横线，截得 m′、n′。', ['z_measure','z_level','m_v','n_v'], anchor=['z_level'])
    q.beat('transfer-m', '从 m′ 向下对正，交 ab 于 m。', ['m_transfer','m_h'])
    q.beat('transfer-n', '从 n′ 向下对正，交 bc 于 n。', ['n_transfer','n_h'])
    q.beat('join-mn', '连 m、n。这条线上的点都距 H 面 15 mm。', ['mn_h','space_level'], anchor=['mn_h'])
    q.section('depth', '找距 V 面 20 mm 的点')
    q.beat('depth-line', '在 X 轴下方 20 mm 处画横线，交 mn 于 k。', ['y_measure','y_level','k_h','space_K'], anchor=['y_level','k_h'])
    q.beat('k-project', '向上对正，交 m′n′ 得 k′。', ['k_transfer','k_v'], anchor=['k_v'])
    q.beat('finish', '保留 k、k′。', hide=['z_measure','z_level','m_v','n_v','m_transfer','n_transfer','m_h','n_h','mn_h','space_level','y_measure','y_level','k_transfer'], anchor=['k_v','k_h'], highlight=False)
    return q


def build(photos=(None,None),include_workbook=True):
    scenes, sources, tasks = {}, {}, []
    for exercise, photo in zip((polygon(), point()), photos):
        if photo:
            original = Path(photo).read_bytes()
            if exercise.photo.exists() and exercise.photo.read_bytes() != original:
                raise SystemExit(f'Existing photo differs: {exercise.photo}')
            if not exercise.photo.exists():
                exercise.photo.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(photo, exercise.photo)
        path, task, source = exercise.record()
        scenes[exercise.scene] = path
        sources[exercise.id] = source
        tasks.append(task)
        print(exercise.title, sum(len(g['beats']) for g in exercise.groups), 'beats')
    write(APP / PLANES, {'schema_version': 1, 'id': 'plane', 'scenes': scenes, 'sources': sources, 'tasks': tasks})
    if include_workbook:
        from build_workbook import build as supplement
        supplement('plane')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--polygon-photo')
    parser.add_argument('--point-photo')
    args = parser.parse_args()
    build((args.polygon_photo,args.point_photo))
