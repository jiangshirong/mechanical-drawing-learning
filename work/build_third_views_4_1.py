"""Exercise 4-1. Complete one orthographic view from two given views."""
import json
from hashlib import sha256

from PIL import Image, ImageDraw
from build_cut_extra import ProjectionLesson, iso_ink
from build_missing_lines_4_4 import block, box2, prism_xz
from course_construction import pose
from course_geometry import APP, ROOT, Manifold, Scene, add_body, write_json

SOURCE = ROOT/'学习资料/补充题/组合体补第三视图4-1/原始照片.jpg'
CHAPTER = APP/'模型/course/combination.json'
NAMES = ['斜切工字形件', '斜顶缺口块', '开槽四棱台']


class Exercise(ProjectionLesson):
    def __init__(self, part):
        self.part = part
        self.id = f'combination-4-1-{part}'
        self.sid = self.id.replace('-', '_')
        self.title = f'4-1（{part}）{NAMES[part-1]}'
        self.image = f'assets/course_sources/{self.id}-clean.png'
        self.statement = '补画左视图。' if part == 2 else '补画俯视图。'
        self.s = Scene(self.sid, views=('front',))
        self.groups, self.guides = [], []
        self.origins = dict(front=(-49, 0), top=(-49, 54), side=(44, 0))
        self.camera = dict(yaw=-.78, pitch=.49)
        self.s.data['provenance'] = dict(kind='user_supplied_supplement', units='teaching_units',
            source=SOURCE.relative_to(ROOT).as_posix(), sha256=sha256(SOURCE.read_bytes()).hexdigest(),
            note='两面投影与轴测图取自第4-1题对应小题。原题未标尺寸，按图示比例重建。')
        self.s.data['parameters'] = dict(view_origins=self.origins, part=part)

    def given(self, key, view, points, style='solid'):
        return self.ink('given_'+key, [view(*p) for p in points], given=True, style=style)

    def edge(self, key, points, style='solid'):
        return self.ink('result_'+key, points, style=style)

    def begin(self, body, left, right, depth, height):
        self.body = body
        assert body.volume() > 0 and len(body.decompose()) == 1
        add_body(self.s, 'body', body, project_views=False)
        f, t, w = self.f, self.t, self.w
        self.s.entity('names', labels=[dict(view='front', text=name, at=p, size=15, fixed=True, background=False)
            for name, p in [('主视', f(left, height+6)), ('左视', w(-depth, height+6)), ('俯视', t(left, -depth-6))]], ink='63757b')
        self.group('place', '确定视图位置')
        self.beat('given', self.statement, kind='problem', anchor=['given_front'])
        if self.part == 2:
            at = w(-depth, 0)
            line = self.guide('baseline', f(right, 0), at)
            text = '左视图在主视图右方。向右延长底边，留出间距，选定左下角。'
            ha = self.guide('back_level', t(right, -depth), self.turn(-depth))
            va = self.guide('back_depth', at, self.turn(-depth))
        else:
            at = t(right, -depth)
            line = self.guide('alignment', f(right, 0), at)
            text = '俯视图在主视图正下方。从右端向下对正，留出间距，选定俯视图右上角。'
            ha = self.guide('back_level', at, self.turn(-depth))
            va = self.guide('back_depth', w(-depth, 0), self.turn(-depth))
        mark = self.dots('start_corner', at)
        self.chain('place', text, [[line], [mark]])
        self.chain('meet', '把俯视图的后边向右引、左视图的左边向下引，两线交于一点。',
                   [[ha, va], [self.dots('pivot', self.turn(-depth))]])
        miter = self.ink('miter', [self.turn(-depth), self.turn(depth+3)], guide=True)
        self.beat('miter', '三角尺的直角边贴水平线，45° 斜边过交点，向右下画转向线。', [miter])
        self.group('outside', '画外轮廓')
        if self.part == 2:
            guides = self.transfer('outer', t(right, depth), depth, height)
            level = self.guide('height', f(right, height), w(depth, height))
            outline = self.edge('frame', [w(*p) for p in box2(-depth, 0, depth, height)])
            self.chain('bounds', '俯视图前边转向上，定右边。主视图顶边向右引，定高度。', [guides, [level]])
        else:
            guides = self.depth_to_plan('outer', depth, 0, left)
            align = self.guide('left_edge', f(left, 0), t(left, depth))
            outline = self.edge('frame', [t(*p) for p in box2(left, -depth, right, depth)])
            self.chain('bounds', '左视图右端向下，到 45° 线再向左。它与主视图左端的下引线相交，定出俯视图左下角。',
                       [guides, [align], [self.dots('opposite', t(left, depth))]])
        self.beat('frame', '连接四角，画出外轮廓。', [outline], [k for k in self.guides if k != 'miter'])

    def depth_to_plan(self, key, y, z, x):
        pivot = self.turn(y)
        return [self.guide(key+'_down', self.w(y, z), pivot), self.guide(key+'_left', pivot, self.t(x, y))]

    def construct(self, key, text, stages, edges):
        guides = [v for stage in stages for v in stage]
        self.chain(key, text, [*stages, edges], final_hide=guides)

    def i_section(self):
        f, t, w = self.f, self.t, self.w
        left, right, b, web, h = -34, 34, 20, 8, 40
        def start(z):
            return left+.6*z
        def layer(low, high, half):
            return prism_xz([(start(low),low),(right,low),(right,high),(start(high),high)],-half,half)
        body = layer(0,10,b) + layer(10,30,web) + layer(30,h,b)
        self.given('front', f, [(left,0),(right,0),(right,h),(start(h),h),(left,0)])
        for z in (10,30):
            self.given('ledge'+str(z), f, [(start(z),z),(right,z)])
        self.given('side', w, [(-b,0),(b,0),(b,10),(web,10),(web,30),(b,30),(b,h),
                               (-b,h),(-b,30),(-web,30),(-web,10),(-b,10),(-b,0)])
        self.given('axis', w, [(0,-4),(0,h+4)], 'axis')
        self.begin(body,left,right,b,h)
        self.group('steps','画斜端和腹板')
        axis = self.edge('axis', [t(left-3,0),t(right+3,0)], 'axis')
        self.construct('center','从左视中心线转出俯视的对称中心线。',[self.depth_to_plan('axis',0,0,left)], [axis])
        guides = [self.depth_to_plan('web'+str(i), y, 10, left) for i,y in enumerate((-web,web))]
        self.chain('web','从工字形细腰两侧转到俯视图，定出腹板的两侧位置。',guides)
        for z, text in [(10,'下翼板上表面的左端，从主视图斜边下折点对正。腹板两旁各画一段。'),
                        (30,'上翼板下表面的左端，从上折点对正。两翼露出的端棱也各画一段。')]:
            x = start(z)
            g = self.guide(f'ledge_drop{z}', f(x,z), t(x,b))
            edges = [self.edge(f'ledge{z}_{i}', [t(x,s*web),t(x,s*b)]) for i,s in enumerate((-1,1))]
            self.construct('ends'+str(z), text, [[g]], edges)
        x = start(h)
        g = self.guide('top_drop',f(x,h),t(x,b))
        self.construct('crest','斜面与顶面的交线横贯整个上翼板。从主视图顶边左端对正，画通。',[[g]],
                       [self.edge('crest',[t(x,-b),t(x,b)])])
        visible = [self.edge('web_tip'+str(i),[t(start(10),y),t(start(30),y)]) for i,y in enumerate((-web,web))]
        self.beat('exposed','两组短线之间，腹板的两条斜棱从上方可见，连实线。',visible,
                  [v for stage in guides for v in stage])
        hidden = [self.edge('web_back'+str(i),[t(start(30),y),t(right,y)],'dashed') for i,y in enumerate((-web,web))]
        self.beat('hidden','再向右，腹板被上翼板盖住。两条线从这里改画虚线，直到右端。',hidden)

    def fork(self):
        f,t,w = self.f,self.t,self.w
        left,right,b,h = -26,26,20,24
        crest,inner,low = -3,-13,9
        opening,throat = 12,6
        high = low+(h-low)*(inner-left)/(crest-left)
        outline = [(left,0),(right,0),(right,h),(crest,h),(left,low),(left,0)]
        self.given('front',f,outline)
        self.given('recess',f,[(inner,0),(inner,high)],'dashed')
        self.given('top',t,[(left,-b),(right,-b),(right,b),(left,b),(left,opening),
                            (inner,throat),(inner,-throat),(left,-opening),(left,-b)])
        self.given('crest',t,[(crest,-b),(crest,b)])
        self.given('center',t,[(left-4,0),(right+4,0)],'axis')
        roof = prism_xz(outline[:-1],-b,b)
        slot = Manifold.hull_points([(x,y,z) for x,half in [(left-1,opening+(opening-throat)/(inner-left)),
                                    (inner,throat)] for y in (-half,half) for z in (-1,h+1)])
        self.begin(roof-slot,left,right,b,h)
        self.group('notch','从左边看缺口')
        for key,x,d,z,desc in [('mouth',left,opening,low,'槽口'),('end',inner,throat,high,'槽内端')]:
            guides = [self.transfer(f'{key}{i}',t(x,y),y,z) for i,y in enumerate((-d,d))]
            self.chain(key+'-width',f'从俯视图{desc}的两个角向右引，到 45° 线后向上，定两条竖线。',guides)
            level = self.guide(key+'_height',f(x,z),w(b,z))
            points = self.dots(key+'_points',w(-d,z),w(d,z))
            self.chain(key+'-height',('主视图斜边的低端定槽口高度。' if key=='mouth' else
                       '主视图虚线与斜边的交点，给出槽内端的高度。')+'向右引到刚画的两条竖线。',[[level],[points]])
            edges = [self.edge(key+'_post'+str(i),[w(y,0),w(y,z)]) for i,y in enumerate((-d,d))]
            intervals = [(-b,-d),(d,b)] if key=='mouth' else [(-d,d)]
            edges.extend(self.edge(key+'_rim'+str(i),[w(a,z),w(c,z)]) for i,(a,c) in enumerate(intervals))
            self.beat(key+'-edges','槽口向下连到底。左右两侧各画一段横边，中间留空。' if key=='mouth' else
                      '槽内端正对视线，连上边和两条竖边，画实线。',edges,
                      [level,points,*[v for stage in guides for v in stage]])
        self.beat('slopes','同一侧的槽口角和槽内端角相连。两条斜线就是槽壁与斜顶相交的棱。',
                  [self.edge('slope'+str(i),[w(s*opening,low),w(s*throat,high)]) for i,s in enumerate((-1,1))])
        center = self.transfer('mid',t(right,0),0,0)
        self.construct('axis','俯视图的对称中心线转到左视图，画竖直细点画线。',[center],
                       [self.edge('axis',[w(0,-3),w(0,h+3)],'axis')])

    def frustum(self):
        f,t,w = self.f,self.t,self.w
        base,cap,h,slot,floor = 30,16.5,56,8.5,24
        floor_extent = base+(cap-base)*floor/h
        outer = Manifold.hull_points([(x,y,z) for b,z in ((base,0),(cap,h)) for x in (-b,b) for y in (-b,b)])
        self.given('front',f,[(-base,0),(base,0),(cap,h),(slot,h),(slot,floor),(-slot,floor),
                              (-slot,h),(-cap,h),(-base,0)])
        self.given('side',w,[(-base,0),(base,0),(cap,h),(-cap,h),(-base,0)])
        self.given('floor',w,[(-floor_extent,floor),(floor_extent,floor)],'dashed')
        for view,key in [(f,'front'),(w,'side')]:
            self.given(key+'_axis',view,[(0,-4),(0,h+4)],'axis')
        self.begin(outer-block(-slot,slot,-base-1,base+1,floor,h+1),-base,base,base,h)
        self.group('top','定顶面与槽口')
        guides = [self.depth_to_plan('cap'+str(i),y,h,-cap) for i,y in enumerate((-cap,cap))]
        drops = [self.guide('cap_drop'+str(i),f(x,h),t(x,cap)) for i,x in enumerate((-cap,cap))]
        corners = self.dots('top_corners',*[t(x,y) for x in (-cap,cap) for y in (-cap,cap)])
        self.chain('corners','主视图给顶面左右位置，左视图给前后位置。两组对应线相交，定出四个顶角。',
                   [*guides,drops,[corners]],final_hide=[*drops,*[v for g in guides for v in g]])
        ridges = [self.edge(f'ridge{i}{j}',[t(s*base,u*base),t(s*cap,u*cap)])
                  for i,s in enumerate((-1,1)) for j,u in enumerate((-1,1))]
        self.beat('ridges','每个底角连到同一侧的顶角，画出四条斜棱。',ridges)
        sides = [self.edge('cap_side'+str(i),[t(x,-cap),t(x,cap)]) for i,x in enumerate((-cap,cap))]
        self.beat('sides','连接左右两侧各自的前后顶角。',sides)
        drops = [self.guide('slot_drop'+str(i),f(x,floor),t(x,floor_extent)) for i,x in enumerate((-slot,slot))]
        rims = [self.edge(f'rim{i}{j}',[t(s*cap,y),t(s*slot,y)]) for i,s in enumerate((-1,1)) for j,y in enumerate((-cap,cap))]
        self.chain('mouth','从主视图两槽壁向下对正。顶面的前后边各画到槽口为止，中间留空。',[drops,rims])
        guides = [self.depth_to_plan('bottom'+str(i),y,floor,-slot) for i,y in enumerate((-floor_extent,floor_extent))]
        marks = self.dots('floor_corners',*[t(x,y) for x in (-slot,slot) for y in (-floor_extent,floor_extent)])
        self.chain('ends','左视图槽底虚线的两端，经 45° 线转到俯视图，与两条槽壁线交出四点。',
                   [*guides,[marks]],final_hide=[*drops,*[v for g in guides for v in g]])
        self.beat('floor','从上方能看见槽底。连两端的短边，再沿两侧连通槽口，均画实线。',
                  [self.edge('slot', [t(*p) for p in box2(-slot,-floor_extent,slot,floor_extent)])])
        for i,(label,view) in enumerate([('竖直',f),('水平',w)]):
            if i == 0:
                g = self.guide('mid_drop',view(0,0),t(0,-base))
                pts = [t(0,-base-3),t(0,base+3)]
                stages = [[g]]
            else:
                stages = [self.depth_to_plan('mid',0,0,-base)]
                pts = [t(-base-3,0),t(base+3,0)]
            self.construct('axis'+str(i),f'将中心线对到俯视图，补{label}细点画线。',stages,
                           [self.edge('axis'+str(i),pts,'axis')])

    def export(self):
        [self.i_section,self.fork,self.frustum][self.part-1]()
        self.beat('clean','擦去作图辅助线。',hide=self.guides,anchor=[])
        initial = dict(scene=self.sid, parts={k:pose() for k,e in self.s.data['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup'] = initial
        self.clean_image(self.statement,size=(1260,1110),origin=(558,515),title=self.title+'   '+self.statement)
        # Draw the axonometric reference from the same solid, in the free lower-right area.
        with Image.open(APP/self.image) as src:
            image = src.copy()
        draw = ImageDraw.Draw(image)
        lines = list(iso_ink(self.body.rotate((0,0,48))))
        xs,ys = zip(*(p for line in lines for p in line))
        scale = min(350/(max(xs)-min(xs)),325/(max(ys)-min(ys)))
        for line in lines:
            draw.line([(930+(x-(min(xs)+max(xs))/2)*scale,825+(y-(min(ys)+max(ys))/2)*scale)
                       for x,y in line],fill='#263747',width=4)
        image.save(APP/self.image)
        return dict(id=self.id,title=self.title,statement=self.statement,source_questions=[],source_image=self.image,
                    lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))


def build(course):
    scenes = {}
    for part in (1,2,3):
        item = Exercise(part)
        task = item.export()
        path = f'assets/course_scenes/{item.sid}.json'
        scenes[item.sid] = item.s.data
        write_json(APP/path,item.s.data)
        course['scenes'][item.sid] = path
        course['tasks'] = [row for row in course['tasks'] if row['id'] != item.id]+[task]
    return scenes


if __name__ == '__main__':
    course = json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)
    from build_navigation import build as publish
    publish()
