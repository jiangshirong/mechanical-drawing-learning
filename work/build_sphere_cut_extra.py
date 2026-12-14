"""Exercise 2-42: a straight, centered slot through the top of a hemisphere."""
import json
from hashlib import sha256
from math import acos, asin, cos, pi, sin, sqrt, tau

from build_cone_cut_extra import arc, tube
from build_cut_extra import CHAPTER, ProjectionLesson
from course_construction import pose
from course_geometry import APP, ROOT, Manifold, Scene, add_body, path, write_json

SOURCE = ROOT/'学习资料/补充题/半球开槽2-42/聊天附件.jpg'
R, A, Z = 30, 10.5, 14.5
FLOOR_R = sqrt(R*R-Z*Z)
WALL_R = sqrt(R*R-A*A)
END_D = sqrt(WALL_R*WALL_R-Z*Z)
STATEMENT = '求圆球的截交线，完成其水平投影和侧面投影。'


class SphereSlotLesson(ProjectionLesson):
    number = 42
    id = 'cut-sphere-2-42'
    sid = id.replace('-','_')
    image = f'assets/course_sources/{id}-clean.png'

    def __init__(self):
        self.origins = {'front':[-52,0],'top':[-52,53],'side':[31,0]}
        self.groups, self.guides = [], []
        self.camera = {'yaw':-.64,'pitch':.65}
        self.whole = Manifold.sphere(R,128).split_by_plane([0,0,1],0)[0]
        slot = Manifold.cube([2*A,2*R+4,R+2-Z]).translate([-A,-R-2,Z])
        self.body = self.whole-slot
        self.removed = self.whole^slot
        self.s = Scene(self.sid,views=('front',))
        add_body(self.s,'body',self.body,project_views=False)
        self.s.data['parameters'] = dict(radius=R,slot_half_width=A,floor_height=Z,view_origins=self.origins)
        self.s.data['provenance'] = dict(kind='user_supplied_supplement',units='teaching_units',
            source=SOURCE.relative_to(ROOT).as_posix(),sha256=sha256(SOURCE.read_bytes()).hexdigest(),
            note='从聊天附件重绘印刷轮廓。未注尺寸用教学比例。勾记、浅色草图和二维码未采用。')
        self.s.entity('view_names',labels=[dict(view='front',text=text,at=at,size=16,fixed=True,background=False)
            for text,at in [('正面',[-82,-R-13]),('水平',[-82,11]),('侧面',[1,-R-13])]],ink='63757b')

    def setup(self):
        f,t,w = self.f,self.t,self.w
        for key,pts in [
            ('front_axis',[f(0,-5),f(0,R+3)]), ('top_axis_h',[t(-R-6,0),t(R+6,0)]),
            ('top_axis_v',[t(0,-R-4),t(0,R+4)]),
        ]:
            self.ink(key,pts,given=True,style='axis')
        self.s.entity('side_datum',paths={'front':[
            path([w(-9,0),w(9,0)],width=1.05),path([w(0,-6),w(0,9)],width=1.05)
        ]},visible=True,ink='65727a')
        self.ink('given_front_base',[f(-R,0),f(R,0)],given=True)
        self.ink('given_front_slot',[f(-A,WALL_R),f(-A,Z),f(A,Z),f(A,WALL_R)],given=True)
        angle = acos(A/R)
        for i,(start,end) in enumerate(((0,angle),(pi-angle,pi))):
            self.ink(f'given_front_arc_{i}',[f(x,z) for x,z in arc(R,start,end)],given=True)
        self.ink('given_top_circle',[t(x,d) for x,d in arc(R,0,tau)],given=True)

    def boundaries(self):
        floor_angle = acos(A/FLOOR_R)
        floor = [[[x,y,Z] for x,y in arc(FLOOR_R,start,end,64)] for start,end in
                 ((floor_angle,pi-floor_angle),(-floor_angle,-pi+floor_angle))]
        wall = [[[x,y,z] for y,z in arc(WALL_R,asin(Z/WALL_R),pi-asin(Z/WALL_R))] for x in (-A,A)]
        seam = [[[x,-END_D,Z],[x,END_D,Z]] for x in (-A,A)]
        return floor,wall,seam

    def read_cut(self,floor,wall,seam):
        add_body(self.s,'uncut',self.whole,visible=False,project_views=False)
        add_body(self.s,'removed',self.removed,visible=False,project_views=False,color='839eaf')
        self.beat('remove','移开顶部这块料，露出一个槽底和两面槽壁。',anchor=['body'])
        beat = self.groups[-1]['beats'][-1]
        beat['focus'] = []
        beat['setup'] = {'parts':{'body':pose(0),'uncut':pose()}}
        lifted = {**pose(),'move':[12,0,31]}
        beat['action'] = {'duration':2.05,'keyframes':[
            {'at':0.,'parts':{'body':pose(),'uncut':pose(0),'removed':pose()}},
            {'at':.73,'parts':{'removed':lifted}},
            {'at':.98,'parts':{'removed':lifted}},
        ],'parts':{'removed':{**lifted,'visibility':0}}}
        highlights = []
        for name,curves,copy in (
            ('walls',wall,'槽壁碰到球面，形成两条圆弧。正视图把它们投成两条竖线。'),
            ('floor',floor,'槽底碰到球面，形成前后两段圆弧。'),
            ('seams',seam,'槽壁和槽底相接，还形成两条直棱。正视图里就是槽底的两个角点。'),
        ):
            dots = {'front':[self.f(x,Z) for x in (-A,A)]} if name=='seams' else {}
            edge = self.s.entity(f'preview_{name}',mesh=tube(curves),dots=dots,visible=False,
                color='ffcf78',role='attention')
            self.beat('identify-'+name,copy,[edge],highlights,anchor=[edge,'given_front_slot'])
            highlights.append(edge)
        return highlights

    def top_view(self,floor,wall,hide):
        f,t = self.f,self.t
        self.group('top','补水平投影')
        chord = self.guide('floor_diameter',f(-FLOOR_R,Z),f(FLOOR_R,Z))
        drops = [self.guide(f'diameter_down_{i}',f(x,Z),t(x,0)) for i,x in enumerate((-FLOOR_R,FLOOR_R))]
        circle = self.ink('floor_circle',[t(x,d) for x,d in arc(FLOOR_R,0,tau)],guide=True)
        self.chain('floor-circle','延长正视图的槽底线到球面。两端往下投，定出俯视辅助圆的直径。',
                   [[chord],drops,[circle]],hide=hide,final_hide=[chord,*drops])
        projection = [self.guide(f'corner_down_{i}',f(x,Z),t(x,END_D)) for i,x in enumerate((-A,A))]
        ends = self.dots('top_corners',*[t(x,d) for x in (-A,A) for d in (-END_D,END_D)])
        self.chain('corners','从槽底两个角点向下投，每条线和辅助圆交两点。',[[*projection],[ends]])
        rims = [self.ink(f'result_top_wall_{i}',[t(x,-y) for x,y,_ in curve],world=curve)
                for i,curve in enumerate(wall)]
        self.beat('wall-lines','各连同壁的两点。槽壁圆弧投成直线，和槽底直棱重合。',rims,projection)
        caps = [self.ink(f'result_top_floor_{i}',[t(x,-y) for x,y,_ in curve],world=curve)
                for i,curve in enumerate(floor)]
        self.chain('floor-arcs','在两壁之间描出前后两段圆弧。',[[key] for key in caps],final_hide=[circle])
        return rims+caps

    def side_view(self,wall):
        f,t,w = self.f,self.t,self.w
        self.group('side','补侧面投影')
        miter = self.ink('miter',[f(R,0),self.turn(R+4)],guide=True)
        self.beat('miter','用 45° 三角尺，从正视图右下角画转向线。',[miter])
        base_paths = [self.transfer(f'base_{i}',t(0,d),d,0) for i,d in enumerate((-R,R))]
        base_height = self.guide('base_level',f(R,0),w(R,0))
        base_dots = self.dots('side_base_ends',w(-R,0),w(R,0))
        base = self.ink('result_side_base',[w(-R,0),w(R,0)])
        axis = self.ink('result_side_axis',[w(0,-5),w(0,R+3)],style='axis')
        self.chain('base','把俯视外圆的上下端转到侧面，定出底边两端。',
                   [[base_height],*base_paths,[base_dots],[base,axis]],final_hide=[base_height,*sum(base_paths,[]),'side_datum'])
        height = self.guide('floor_level',f(A,Z),w(FLOOR_R,Z))
        ends = [self.transfer(f'wall_end_{i}',t(A,d),d,Z) for i,d in enumerate((-END_D,END_D))]
        mark = self.dots('side_wall_ends',w(-END_D,Z),w(END_D,Z))
        self.chain('wall-ends','同一槽壁的前后两点转到槽底高度。另一壁的投影与它重合。',
                   [[height],*ends,[mark]],final_hide=sum(ends,[]))
        ledge_paths = [self.transfer(f'floor_end_{i}',t(0,d),d,Z) for i,d in enumerate((-FLOOR_R,FLOOR_R))]
        ledge_mark = self.dots('side_floor_ends',w(-FLOOR_R,Z),w(FLOOR_R,Z))
        self.chain('floor-ends','再转出俯视圆弧的最前端和最后端。侧视横边到这里结束。',
                   [*ledge_paths,[ledge_mark]],final_hide=[height,*sum(ledge_paths,[])])
        peak_guide = self.guide('wall_peak_level',f(A,WALL_R),w(0,WALL_R))
        peak = self.dots('side_wall_peak',w(0,WALL_R))
        radius = self.guide('wall_compass_radius',w(0,0),w(0,WALL_R))
        self.chain('wall-radius','把槽壁最高处向右投到轴线上。从底边中点量到这里，就是画弧的半径。',
                   [[peak_guide,peak],[radius]],final_hide=[peak_guide])
        upper = self.ink('result_side_wall',[w(-y,z) for _,y,z in wall[0]])
        self.chain('wall-arc','以底边中点为圆心，画过最高点的圆弧，两端停在槽底的两个点上。',
                   [[upper]],final_hide=[radius])
        outer,ledges = [],[]
        beta = asin(Z/R)
        for i,sign in enumerate((-1,1)):
            outer.append(self.ink(f'result_side_outer_{i}',[w(sign*d,z) for d,z in arc(R,0,beta)]))
            ledges.append(self.ink(f'result_side_ledge_{i}',[w(sign*FLOOR_R,Z),w(sign*END_D,Z)]))
        self.chain('outer','以底边中点为圆心，按底边半宽画下方圆弧，再连两侧短横边。',[outer,ledges])
        hidden = self.ink('result_side_seam',[w(-END_D,Z),w(END_D,Z)],style='dashed')
        self.beat('hidden','中间这段接缝被近侧球体挡住，两条棱投到同一处，合画一条虚线。',[hidden])
        self.groups[-1]['beats'][-1]['camera'] = {'yaw':-pi/2,'pitch':0}
        return [upper,hidden]

    def teach(self):
        self.setup()
        floor,wall,seam = self.boundaries()
        self.group('read','先认槽壁和槽底')
        self.beat('given','求截交线，补画水平、侧面投影。',kind='problem',anchor=['given_front_slot'])
        previews = self.read_cut(floor,wall,seam)
        top = self.top_view(floor,wall,previews)
        side = self.side_view(wall)
        self.beat('clean','擦去辅助线，保留成图。',hide=self.guides,anchor=top+side)

    def exports(self):
        scene = self.s.data
        initial = dict(scene=self.sid,parts={k:pose() for k,e in scene['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup'] = initial
        task = dict(id=self.id,title='2-42 半球开槽：补水平、侧面投影',statement=STATEMENT,
            source_questions=[],source_image=self.image,
            lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return scene,task


def build(course):
    lesson = SphereSlotLesson()
    lesson.teach()
    scene,task = lesson.exports()
    relative = f'assets/course_scenes/{lesson.sid}.json'
    write_json(APP/relative,scene)
    lesson.clean_image(STATEMENT,size=(1280,940),origin=(625,355))
    course['scenes'][lesson.sid] = relative
    course['tasks'] = [t for t in course['tasks'] if t['id']!=lesson.id]+[task]
    print(task['title'],sum(len(g['beats']) for g in lesson.groups),'beats',flush=True)
    return {lesson.sid:scene}


if __name__=='__main__':
    course = json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)
