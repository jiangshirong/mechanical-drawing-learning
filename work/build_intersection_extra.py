"""Exercises 2-46 (2)–(4), authored from the printed orthographic views."""
import argparse
import json
import shutil
from dataclasses import dataclass
from hashlib import sha256
from math import cos, pi, sin, sqrt
from pathlib import Path

from build_cone_cut_extra import arc, tube
from build_cut_extra import ProjectionLesson
from course_construction import pose
from course_curve_template import restore_views, teach_template
from drafting_triangle import write_svg
from course_geometry import APP, ROOT, Scene, add_body, cylinder, write_json
from course_intersection_teaching import FRONT

ARCHIVE = ROOT/'学习资料/补充题/相贯线2-46'
CHAPTER = APP/'模型/course/intersection_solids.json'
STATEMENT = '根据相贯线的已知投影，补画第三投影。'


@dataclass(frozen=True)
class Curve:
    key: str
    radius: float
    branch: float
    sign: int
    hidden: bool

    def point(self, angle):
        depth = self.branch*sin(angle)
        extent = sqrt(max(0.,(self.radius-depth)*(self.radius+depth)))
        return [self.branch*cos(angle),depth,self.sign*extent]

    def trace(self):
        return [self.point(i*pi/96) for i in range(97)]


class Example(ProjectionLesson):
    def __init__(self,number):
        self.number = 46
        self.part = number
        self.rotated = number==2
        self.id = f'intersection-2-46-{number}'
        self.sid = self.id.replace('-','_')
        self.image = f'assets/course_sources/{self.id}-clean.png'
        self.groups,self.guides = [],[]
        self.origins = {'front':[-50,0],'top':[-50,85],'side':[52,0]}
        self.R = 30
        self.r = {2:17,3:17.5,4:18}[number]
        self.length = {2:35,3:49,4:40}[number]
        self.cap = {2:39,3:51,4:32}[number]
        self.a = {2:20,3:30,4:18}[number]
        self.b = {2:11.5,3:17.5,4:10}[number]
        self.camera = {'yaw':-.65,'pitch':.43}
        self.cut_camera = {'yaw':-.38,'pitch':.1}
        R,r,a,b = self.R,self.r,self.a,self.b
        upper_bore = a if number==4 else b
        self.curves = [Curve('outer_upper',R,a,1,False),Curve('inner_upper',r,upper_bore,1,True)]
        if number!=2:
            self.curves += [Curve('outer_lower',R,b,-1,False),Curve('inner_lower',r,b,-1,True)]
        main = cylinder(R,2*self.length,'x',(-self.length,0,0))
        cavity = cylinder(r,2*self.length+2,'x',(-self.length-1,0,0))
        if number==4:
            body = main-(cavity+cylinder(a,self.cap+2)+cylinder(b,self.cap+2,centre=(0,0,-self.cap-2)))
        else:
            outside = main+cylinder(a,self.cap)
            floor = -1 if self.rotated else -R-2
            body = outside-(cavity+cylinder(b,self.cap+2-floor,centre=(0,0,floor)))
        self.body = body.rotate([0,-90,0]) if self.rotated else body
        assert len(self.body.decompose())==1
        self.s = Scene(self.sid,views=('front',))
        add_body(self.s,'body',self.body,project_views=False)
        add_body(self.s,'cutaway',self.body.split_by_plane([0,1,0],0)[0],visible=False,project_views=False)
        self.s.data['parameters'] = dict(part=number,main_outer=R,main_inner=r,branch_a=a,branch_b=b,
            length=self.length,cap=self.cap,view_origins=self.origins)
        source = ARCHIVE/('原始照片1.jpg' if self.rotated else '原始照片2.jpg')
        self.s.data['provenance'] = dict(kind='user_supplied_supplement',units='teaching_units',
            note='按照片中的印刷三视图重绘；去除手写标记；未注尺寸按教学比例。',
            source=source.relative_to(ROOT).as_posix(),sha256=sha256(source.read_bytes()).hexdigest())
        self.s.entity('view_names',labels=[dict(view='front',text=text,at=p,size=16,fixed=True,background=False)
            for text,p in [('正面',[-94,-max(R,self.cap)-14]),('侧面',[18,-max(R,self.cap)-14]),
                           ('水平',[-94,50 if self.rotated else 44])]],ink='63757b')

    def world(self,p):
        x,y,z = p
        return [-z,y,x] if self.rotated else p

    def project(self,p,view):
        x,y,z = p
        return {'front':self.f(x,z),'top':self.t(x,-y),'left':self.w(-y,z)}[view]

    def given(self,key,coords,style='solid'):
        return self.ink('given_'+key,coords,given=True,style=style)

    def setup_rotated(self):
        f,t,w = self.f,self.t,self.w
        R,r,a,b,L,C = self.R,self.r,self.a,self.b,self.length,self.cap
        self.given('front_main',[f(-R,a),f(-R,L),f(R,L),f(R,-L),f(-R,-L),f(-R,-a)])
        self.given('front_branch',[f(-R,a),f(-C,a),f(-C,-a),f(-R,-a)])
        for i,z in enumerate((-1,1)):
            self.given(f'front_inner_{i}',[f(-r,z*L),f(-r,z*b),f(-C,z*b)],'dashed')
        self.given('front_far_inner',[f(r,-L),f(r,L)],'dashed')
        self.given('side_box',[w(-R,L),w(R,L),w(R,-L),w(-R,-L),w(-R,L)])
        for i,k in enumerate((a,b)):
            self.given(f'side_ring_{i}',[w(y,z) for y,z in arc(k,0,2*pi)])
        for i,k in enumerate((R,r)):
            self.given(f'top_ring_{i}',[t(x,d) for x,d in arc(k,0,2*pi)])
        for i,s in enumerate((-1,1)):
            self.given(f'side_hidden_{i}',[w(s*r,-L),w(s*r,L)],'dashed')
            self.given(f'top_branch_{i}',[t(-C,s*a),t(-sqrt(R*R-a*a),s*a)])
            self.given(f'top_hidden_{i}',[t(-C,s*b),t(-sqrt(r*r-b*b),s*b)],'dashed')
        self.given('top_end',[t(-C,-a),t(-C,a)])
        self.given('front_boss_axis',[f(-C-6,0),f(-2,0)],'axis')

    def setup_upright(self):
        f,t,w = self.f,self.t,self.w
        R,r,a,b,L,C = self.R,self.r,self.a,self.b,self.length,self.cap
        boss = self.part==3
        opening = b if boss else a
        for i,s in enumerate((-1,1)):
            self.given(f'front_end_{i}',[f(s*b,-R),f(s*L,-R),f(s*L,R),f(s*a,R)])
            self.given(f'front_inner_lo_{i}',[f(s*L,-r),f(s*b,-r),f(s*b,-R)],'dashed')
            self.given(f'front_inner_hi_{i}',[f(s*L,r),f(s*opening,r),f(s*opening,C if boss else R)],'dashed')
            self.given(f'top_bore_{i}',[t(-L,s*r),t(L,s*r)],'dashed')
            self.given(f'side_upper_hidden_{i}',[w(s*opening,sqrt(max(0,r*r-opening*opening))),
                       w(s*opening,C if boss else sqrt(R*R-opening*opening))],'dashed')
            self.given(f'side_lower_hidden_{i}',[w(s*b,-sqrt(r*r-b*b)),w(s*b,-sqrt(R*R-b*b))],'dashed')
        if boss:
            self.given('front_boss',[f(-a,R),f(-a,C),f(a,C),f(a,R)])
            self.given('side_boss',[w(-a,0),w(-a,C),w(a,C),w(a,0)])
        self.given('top_box',[t(-L,-R),t(L,-R),t(L,R),t(-L,R),t(-L,-R)])
        for i,k in enumerate((R,r)):
            self.given(f'side_ring_{i}',[w(y,z) for y,z in arc(k,0,2*pi)])
        for i,k in enumerate((a,b)):
            self.given(f'top_ring_{i}',[t(x,d) for x,d in arc(k,0,2*pi)])

    def setup(self):
        if self.rotated:self.setup_rotated()
        else:self.setup_upright()
        f,t,w = self.f,self.t,self.w
        zmax = self.cap if self.part==3 else (self.length if self.rotated else self.R)
        zmin = -self.length if self.rotated else -self.R
        xlo = -self.cap if self.rotated else -self.length
        xhi = self.R if self.rotated else self.length
        for key,pts in [
            ('front_axis',[f(0,zmin-7),f(0,zmax+7)]),
            ('top_axis_h',[t(xlo-6,0),t(xhi+6,0)]),
            ('top_axis_v',[t(0,-self.R-6),t(0,self.R+6)]),
            ('side_axis_h',[w(-self.R-6,0),w(self.R+6,0)]),
            ('side_axis_v',[w(0,zmin-6),w(0,zmax+6)]),
        ]:
            self.given(key,pts,'axis')
        if not self.rotated:self.given('front_axis_h',[f(xlo-6,0),f(xhi+6,0)],'axis')

    def miter(self):
        pivot = self.turn(0)
        hor = self.guide('miter_h',self.t(0,0),pivot)
        vert = self.guide('miter_v',self.w(0,0),pivot)
        line = self.ink('miter',[self.turn(-self.R-3),self.turn(self.R+3)],guide=True)
        self.chain('miter','从俯视圆心向右、侧视圆心向下。过交点用三角尺画 45° 转向线。',
                   [[hor,vert],[line]],final_hide=[hor,vert])

    def construct(self,curve,key,angle):
        P = self.world(curve.point(angle))
        x,y,z = P
        f,t,w = self.f,self.t,self.w
        top,side,front = t(x,-y),w(-y,z),f(x,z)
        source = side if self.rotated else top
        other = top if self.rotated else side
        pivot = self.turn(-y)
        dot = self.dots(key+'_source',source)
        first_leg = self.guide(key+'_turn_first',source,pivot)
        second_leg = self.guide(key+'_turn_second',pivot,other)
        witness = self.dots(key+'_witness',other)
        up = self.guide(key+'_equal_x',top,front)
        level = self.guide(key+'_equal_z',side,front)
        result = self.dots(key+'_front',front)
        stages = [[dot],[first_leg],[second_leg,witness],[up,level],[result]]
        return stages,[dot,first_leg,second_leg,witness,up,level],result

    def draw_curve(self,curve):
        line = [self.world(p) for p in curve.trace()]
        projected = [self.project(p,'front') for p in line]
        if curve.radius==curve.branch:
            projected = [projected[i] for i in (0,48,96)]
        result = self.ink('result_'+curve.key,projected,style='dashed' if curve.hidden else 'solid')
        # Highlight only the retained half in the cutaway.
        spatial = self.s.entity('space_'+curve.key,mesh=tube([line]),visible=False,color='ffca76',role='attention')
        return result,spatial

    def reading(self):
        self.group('read','看已知投影')
        self.beat('given','补画相贯线的正面投影。',kind='problem',anchor=['given_front_main' if self.rotated else 'given_front_end_0'])
        targets = ['given_side_ring_0','given_top_ring_0']
        if self.rotated:
            text = '直管竖着，支管从左边接入。侧视是支管的圆，俯视是直管的圆。'
        elif self.part==3:
            text = '竖管接在横管上，竖孔钻通到底。上面要补接管处，下面要补出孔处。'
        else:
            text = '横管上面开大孔，下面开小孔。俯视图里，两道孔口各有一个圆。'
            targets.append('given_top_ring_1')
        self.beat('read',text,anchor=targets)
        self.miter()

    def solve(self,curve,first):
        key = curve.key
        if first:
            if self.rotated:
                copy = '在侧视支管外圆取一点。向下转到俯视图，横线与直管外圆相交，取靠左的交点。'
            else:
                copy = '在俯视外圆取一点。转到侧视图，竖线与横管外圆相交，取上面的交点。'
        elif self.rotated:
            copy = '换成两视图里的内圆。仍从侧视取点，转到俯视，取靠左的交点。'
        else:
            face = '内圆' if curve.hidden else '外圆'
            rim = '大圆' if curve.sign>0 and self.part==4 else '小圆'
            height = '上方' if curve.sign>0 else '下方'
            copy = f'在俯视{rim}取点。转到侧视图，取竖线与{face}在{height}的交点。'
        stages,temp,point = self.construct(curve,key+'_sample',.29*pi)
        if first:
            self.chain(key+'-transfer',copy,stages[:3])
            self.chain(key+'-locate','俯视交点向上对正，侧视交点引等高线。两线相交，得到正视点。',
                       stages[3:],final_hide=temp)
        else:
            self.chain(key+'-transfer',copy,stages,final_hide=temp)
        others = [point]
        for tag,angle in (('rim',0),('axis',pi/2)):
            stages,transient,dot = self.construct(curve,key+'_'+tag,angle)
            if self.rotated:
                detail = '在侧视圆的最高点同法取点，确定正视图的上端。' if tag=='rim' else '取侧视圆的最左点，确定正视图中间弯到哪里。'
            else:
                detail = '取俯视圆最右点，同法定右端。' if tag=='rim' else '取俯视圆最靠后的一点，同法定正视轴线上的点。'
            self.chain(key+'-'+tag,detail,stages,final_hide=transient)
            others.append(dot)
        def front_at(angle):
            return self.project(self.world(curve.point(angle)),'front')
        mirrored = [front_at(angle) for angle in (.71*pi,pi)]
        reflection_guides = [self.guide(f'{key}_mirror_guide_{i}',front_at(angle),end)
                             for i,(angle,end) in enumerate(zip((.29*pi,0.),mirrored))]
        mirror = self.dots(key+'_mirror',*mirrored)
        reflection = ('向下引线，在水平轴另一边量相同距离。' if self.rotated
                      else '引等高线，在竖轴另一边量相同距离。')
        self.chain(key+'-mirror',reflection,[reflection_guides,[mirror]],final_hide=reflection_guides)
        result,spatial = self.draw_curve(curve)
        if self.part==2 and first:
            teach_template(self,curve,[*others,mirror],result)
            return result,spatial
        if curve.radius==curve.branch:
            text = '两圆等径，左右距和高低距相等。分两段直线连点。'
        else:
            text = '按顺序平滑连点。'
        text += ' 正视被管壁挡住，画虚线。' if curve.hidden else ' 从正面能看到，画实线。'
        self.chain(key+'-draw',text,[[result]],final_hide=[*others,mirror],anchor=[result])
        return result,spatial

    def teach(self):
        self.setup()
        self.reading()
        labels = {
            'outer_upper':'外壁相贯线' if self.part!=4 else '上孔外口',
            'inner_upper':'内壁相贯线' if self.rotated else '上孔内口',
            'outer_lower':'下孔外口','inner_lower':'下孔内口',
        }
        results,highlights = [],[]
        for i,curve in enumerate(self.curves):
            self.group(curve.key,labels[curve.key])
            result,spatial = self.solve(curve,i==0)
            if self.part==2 and i==1:
                restore_views(self,self.groups[-1]['beats'][0])
            results.append(result)
            highlights.append(spatial)
        self.group('finish','对照空间模型')
        self.camera = self.cut_camera
        self.beat('inside','移开前半边。黄色线落在后半边的外壁和孔壁上。', ['cutaway',*highlights],hide=['body','miter'])
        self.groups[-1]['beats'][-1]['focus'] = []
        self.camera = FRONT
        self.beat('clean','放回材料。正视图保留看得到的实线和被遮挡的虚线。',['body'],hide=['cutaway',*highlights],anchor=results)

    def exports(self):
        scene = self.s.data
        initial = dict(scene=self.sid,parts={k:pose() for k,e in scene['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup'] = initial
        title = {2:'异径圆管相贯',3:'等径圆管相贯',4:'横管上下开孔'}[self.part]
        task = dict(id=self.id,title=f'2-46（{self.part}）{title}',statement=STATEMENT,source_questions=[],source_image=self.image,
                    lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return scene,task


def build(course):
    write_svg(APP)
    output = {}
    for number in (2,3,4):
        example = Example(number)
        example.teach()
        scene,task = example.exports()
        target = f'assets/course_scenes/{example.sid}.json'
        write_json(APP/target,scene)
        # The shared renderer prints the textbook number at the start of the line.
        example.clean_image(f'（{number}） {STATEMENT}',size=(1280,1160),origin=(625,440))
        course['scenes'][example.sid] = target
        course['tasks'] = [t for t in course['tasks'] if t['id']!=task['id']]+[task]
        output[example.sid] = scene
        print(task['title'],sum(len(g['beats']) for g in example.groups),'beats',flush=True)
    return output


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',nargs=2,type=Path)
    paths = parser.parse_args().source
    if paths:
        ARCHIVE.mkdir(parents=True,exist_ok=True)
        for i,source in enumerate(paths,1):
            dest = ARCHIVE/f'原始照片{i}.jpg'
            if dest.exists():
                if dest.read_bytes()!=source.read_bytes():raise SystemExit(f'Existing archive differs: {dest}')
            else:shutil.copyfile(source,dest)
    course = json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)
