"""Supplement 2-45: third view of a horizontally trimmed body of revolution."""
import argparse
import json
import shutil
from hashlib import sha256
from math import asin, cos, pi, sin, sqrt
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from build_cut_extra import INK, ProjectionLesson
from course_construction import pose, trace_stages
from course_geometry import APP, ROOT, CrossSection, Manifold, Scene, add_body, write_json

ID = 'combination-third-2-45'
SID = ID.replace('-', '_')
SOURCE = ROOT/'学习资料/补充题/组合体补俯视图2-45/原始照片.jpg'
CHAPTER = APP/'模型/course/combination.json'
IMAGE = f'assets/course_sources/{ID}-clean.png'
SCENE = f'assets/course_scenes/{SID}.json'
STATEMENT = '根据已知，补画第三视图（二）。'
# The source has no dimensions. These values preserve its printed proportions.
L, J, R, BIG, Z = 24, 69, 18, 26, 11
TIP = L*Z/R
NARROW = sqrt(R*R-Z*Z)
WIDE = sqrt(BIG*BIG-Z*Z)


def arc(a,b,r,n=96):
    return [(r*cos(a+(b-a)*i/n),r*sin(a+(b-a)*i/n)) for i in range(n+1)]


def solid():
    profile = [[0,0],[R,L],[R,J],*[[x,J+y] for x,y in arc(0,pi/2,BIG,96)[:-1]],[0,J+BIG]]
    whole = CrossSection([profile]).revolve(256).rotate([0,90,0])
    clip = Manifold.cube([J+BIG+4,2*BIG+4,BIG+Z+2]).translate([-2,-BIG-2,-BIG-2])
    return whole ^ clip


class Lesson(ProjectionLesson):
    id,sid=ID,SID

    def __init__(self):
        self.s=Scene(SID,views=('front',))
        self.groups,self.guides=[],[]
        self.camera={'yaw':-.77,'pitch':.48}
        self.origins={'front':[-106,0],'top':[-106,57],'side':[40,0]}
        self.body=solid()
        assert len(self.body.decompose())==1
        add_body(self.s,'body',self.body,project_views=False)
        self.s.data['parameters']=dict(cone_length=L,dome_start=J,shaft_radius=R,dome_radius=BIG,
                                       cut_height=Z,view_origins=self.origins)
        self.s.data['provenance']=dict(kind='user_supplied_supplement',units='teaching_units',
            note='依据印刷正面、侧面投影重建；没有原题尺寸。俯视图铅笔作答未采用。',
            source=SOURCE.relative_to(ROOT).as_posix(),sha256=sha256(SOURCE.read_bytes()).hexdigest())
        self.s.entity('view_names',labels=[dict(view='front',text=t,at=p,size=16,fixed=True,background=False)
            for t,p in [('正面',[-106,-29]),('侧面',[14,-29]),('水平',[-106,30])]],ink='63757b')

    def setup(self):
        f,w=self.f,self.w
        self.ink('given_front_axis',[f(-7,0),f(J+BIG+8,0)],given=True,style='axis')
        self.ink('given_side_axis_h',[w(-BIG-6,0),w(BIG+6,0)],given=True,style='axis')
        self.ink('given_side_axis_v',[w(0,-BIG-6),w(0,Z+7)],given=True,style='axis')
        self.ink('given_front_cone',[f(TIP,Z),f(0,0),f(L,-R)],given=True)
        self.ink('given_front_cap',[f(TIP,Z),f(J+WIDE,Z)],given=True)
        self.ink('given_front_cylinder',[f(L,-R),f(J,-R)],given=True)
        for key,x,low in [('cone_joint',L,-R),('shoulder',J,-BIG)]:
            self.ink('given_'+key,[f(x,Z),f(x,low)],given=True)
        self.ink('given_front_dome',[f(J+x,z) for x,z in arc(-pi/2,asin(Z/BIG),BIG)],given=True)
        self.ink('given_side_cap',[w(-WIDE,Z),w(WIDE,Z)],given=True)
        for key,r in [('shaft',R),('dome',BIG)]:
            a=asin(Z/r)
            self.ink('given_side_'+key,[w(d,z) for d,z in arc(pi-a,2*pi+a,r)],given=True)

    def chain(self,key,text,stages,hide=(),final_hide=(),anchors=None):
        shown=[k for stage in stages for k in stage]
        self.beat(key,text,shown,hide,anchor=anchors)
        self.groups[-1]['beats'][-1]['action']=trace_stages(stages,
            lambda k:bool(self.s.data['entities'][k].get('paths')),hide,final_hide)

    def from_side(self,key,depth,height,x):
        m=self.turn(depth)
        return [self.guide(key+'_v',self.w(depth,height),m),
                self.guide(key+'_h',m,self.t(x,depth))]

    def pair(self,key,d,z,x):
        lines=[k for i,sign in enumerate((-1,1)) for k in self.from_side(f'{key}_{i}',sign*d,z,x)]
        mark=self.dots(key+'_points',self.t(x,-d),self.t(x,d))
        return lines,mark

    def drops(self,key,x,z,d):
        return self.guide(key,self.f(x,z),self.t(x,d))

    def top_line(self,key,a,b,z,style='solid'):
        return self.ink('result_'+key,[self.t(*a),self.t(*b)],style=style,
                        world=None if style=='dashed' else [[x,-y,z] for x,y in (a,b)])

    def locate_plan(self):
        f,t,w=self.f,self.t,self.w
        drop=self.guide('tip_drop',f(0,0),t(0,9))
        tip=self.dots('plan_tip',t(0,0))
        self.beat('tip-project','从主视图的锥尖竖直向下引线。俯视图的锥尖就在这条线上。',[drop])
        self.beat('tip-place','在线上选一点作俯视锥尖。上下位置可自定，给半球的前后轮廓留足空位。',[tip])
        axis=self.ink('result_axis',[t(0,0),t(J+BIG+8,0)],style='axis')
        stub=self.ink('result_axis_tip',[t(0,0),t(-6,0)],style='axis')
        self.beat('plan-axis','锥尖在回转轴上。过选好的点画水平细点画线，作为俯视图的中心线。',[axis,stub])

        k=self.turn(0)
        span=BIG+5
        horizontal=self.guide('center_h',t(J+BIG+8,0),[k[0]+span,k[1]])
        vertical=self.guide('center_v',w(0,-BIG-6),k)
        mark=self.dots('center_k',k)
        self.s.data['entities'][mark]['labels']=[dict(view='front',at=k,text='K',fixed=True,background=False)]
        self.chain('meet','俯视中心线向右延长，侧视图的竖直中心线向下延长，交于 K。',
                   [[horizontal],[vertical],[mark]],anchors=[mark])
        scale=span/91
        ruler=self.s.entity('miter_ruler',visible=False,paper_tool=dict(
            origin=k,image='assets/icons/drafting_curve_triangle.svg',
            local_rect=[-scale,-92*scale,94*scale,94*scale],outline=[[0,-span],[span,-span],[0,0]]))
        def placed(delta,alpha=1):
            return dict(move=[delta,delta,0],angle=90,draw=1,visibility=alpha)
        self.beat('fit-square','三角尺的一条直角边贴住水平线，45°尖角对准 K。',[ruler],anchor=[mark])
        self.groups[-1]['beats'][-1]['action']=dict(duration=1.45,parts={ruler:placed(0)},
            keyframes=[dict(at=0.,parts={ruler:dict(move=[6,-6,0],angle=78,draw=1,visibility=0)}),
                       dict(at=.24,parts={ruler:dict(move=[6,-6,0],angle=78,draw=1,visibility=1)})])
        down=self.ink('miter',[k,self.turn(span)],guide=True)
        up=self.ink('miter_upper',[k,self.turn(-span)],guide=True)
        for line in (down,up):self.s.data['entities'][line]['pencil_tip']=True
        self.beat('miter','从 K 沿斜边向右下画 45° 转向线。',[down])
        self.groups[-1]['beats'][-1]['action']['duration']=1.65
        self.beat('miter-extend','沿已画斜线滑动尺子，再从 K 向左上延长。',[up],[horizontal,vertical,mark],anchor=[up])
        clear={v:pose(0) for v in (horizontal,vertical,mark)}
        self.groups[-1]['beats'][-1]['action']=dict(duration=2.65,
            keyframes=[dict(at=.4,parts={ruler:placed(-span),up:pose(1,0)}),
                       dict(at=.5,parts={}),dict(at=.85,parts={up:pose()})],
            parts={up:pose(),ruler:placed(-span,0),**clear})
        return [drop,tip]

    def teach(self):
        self.setup()
        f,t,w=self.f,self.t,self.w
        self.group('outline','先画左段外轮廓')
        self.beat('given','已知正视图、侧视图，补画俯视图。',kind='problem',anchor=['given_front_cap','given_side_dome'])
        self.beat('read','从左到右是圆锥、圆柱、半球。正视图最上面那条直线，是同一个水平削平面。',anchor=['given_front_cap'])
        tip_guides=self.locate_plan()
        at_l=self.drops('join_axis_drop',L,-R,R)
        at_j=self.drops('shoulder_axis_drop',J,-BIG,R)
        tr,marks=self.pair('shaft_max',R,0,L)
        self.chain('shaft-width','侧视图小圆弧最宽处，经 45° 线转到俯视图，定圆柱外轮廓的宽度。',
                   [[at_l,at_j],tr[::2],tr[1::2],[marks]],final_hide=tr,anchors=[marks,*tr])
        edges=[]
        for i,y in enumerate((-R,R)):
            edges.extend([self.top_line(f'cone_outline_{i}',(0,0),(L,y),0),
                          self.top_line(f'shaft_outline_{i}',(L,y),(J,y),0)])
        self.beat('shaft-outline','从已定的锥尖连到圆柱两侧，再沿轴向画出圆柱外轮廓。',edges,[*tip_guides,marks])

        self.group('flat','找削平面的边界')
        tr,marks=self.pair('shaft_cap',NARROW,Z,L)
        self.chain('flat-width','这次取小圆弧与削平线的交点。转到俯视图，定出更窄的两条边。',
                   [tr+[marks]],final_hide=tr,anchors=[marks,*tr])
        flat=[self.top_line(f'shaft_cut_{i}',(L,y),(J,y),Z) for i,y in enumerate((-NARROW,NARROW))]
        self.beat('shaft-flat','在两处接合位置之间画两条平行线。这是圆柱曲面与削平面的交线。',flat)
        c=(L+TIP)/2
        radius=R*c/L
        d=sqrt(radius**2-Z**2)
        start=self.drops('peak_drop',TIP,Z,0)
        mid=self.drops('middle_drop',c,-radius,d)
        size=self.guide('section_radius',f(c,0),f(c,-radius))
        circle=self.ink('section_circle',[w(y,z) for y,z in arc(0,2*pi,radius)],guide=True)
        q=self.dots('section_points',w(-d,Z),w(d,Z))
        peak=self.dots('peak',t(TIP,0))
        self.chain('cone-section','削平线左端对到轴线上。再选一个中间位置，从正视图取半径，在侧面画辅助圆。',
                   [[start,peak],[size,circle,q]],anchors=[size,circle])
        tr,mid_marks=self.pair('cone_mid',d,Z,c)
        self.chain('cone-points','辅助圆与削平线的两个交点，转到俯视图同一位置，得到曲线的中间点。',
                   [[mid],tr+[mid_marks]],final_hide=tr,anchors=[mid_marks,*tr])
        ys=[a+(b-a)*i/48 for a,b in [(-NARROW,-d),(-d,0),(0,d),(d,NARROW)] for i in range(48)]+[NARROW]
        cut=[(L/R*sqrt(y*y+Z*Z),y) for y in ys]
        curve=self.ink('result_cone_cut',[t(x,y) for x,y in cut],world=[[x,-y,Z] for x,y in cut])
        self.beat('cone-curve','沿已求出的点画光滑曲线，接到圆柱的两条平行线。',[curve],
                  [start,peak,mid,size,circle,q,marks,mid_marks])

        self.group('dome','画半球并判断接合线')
        ro,outer_marks=self.pair('dome_max',BIG,0,J)
        ri,inner_marks=self.pair('dome_cap',WIDE,Z,J)
        self.chain('dome-width','大圆弧也取两种宽度：最宽处定外轮廓，和削平线的交点定削平面边界。',
                   [ro+[outer_marks],ri+[inner_marks]],final_hide=[*ro,*ri],anchors=[outer_marks,inner_marks,*ro,*ri])
        arcs=[]
        for key,r,z in [('outline',BIG,0),('flat',WIDE,Z)]:
            samples=[(J+x,y) for x,y in arc(-pi/2,pi/2,r)]
            arcs.append(self.ink('result_dome_'+key,[t(x,y) for x,y in samples],
                                 world=[[x,-y,z] for x,y in samples]))
        self.beat('dome-arcs','以半球端面与轴线的交点为圆心，用两个半径向右各画半圆。',arcs,
                  [outer_marks,inner_marks])
        visible=[]
        for name,x,d in [('cone',L,R),('dome',J,BIG)]:
            for i,sign in enumerate((-1,1)):
                visible.append(self.ink(f'result_{name}_join_visible_{i}',[t(x,sign*NARROW),t(x,sign*d)]))
        self.beat('joins','两个接合处只画两侧露出的线段。中间是连续的平面，不画实线。',visible,[at_l,at_j])
        hidden=[self.top_line('hidden_'+name,(x,-NARROW),(x,NARROW),0,'dashed')
                for name,x in [('cone_join',L),('dome_join',J)]]
        self.beat('hidden','接合棱的中间部分被削平面挡住，画虚线。',hidden)
        self.beat('clean','擦去辅助线，俯视图完成。',hide=[*dict.fromkeys(self.guides)],anchor=[])

    def exports(self):
        initial=dict(scene=SID,parts={k:pose() for k,e in self.s.data['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup']=initial
        task=dict(id=ID,title='2-45 组合体：补俯视图',statement=STATEMENT,source_questions=[],source_image=IMAGE,
            lesson=dict(id=ID,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return self.s.data,task

    def clean_image(self):
        image=Image.new('RGB',(1280,730),'white')
        d=ImageDraw.Draw(image)
        font=ImageFont.truetype(str(APP/'assets/fonts/msyh.ttc'),37)
        d.text((65,50),'2-45  '+STATEMENT,font=font,fill='#'+INK)
        for e in self.s.data['entities'].values():
            if not e['initial']:continue
            for line in e['paths'].get('front',[]):
                pts=[(750+5.9*x,328+5.9*y) for x,y in line['points']]
                if line['style']!='axis':
                    d.line(pts,fill='#'+INK,width=4);continue
                (x,y),(u,v)=pts
                length=sqrt((u-x)**2+(v-y)**2)
                for i in range(0,int(length),32):
                    for a,b in ((0,19),(24,27)):
                        if i+a<length:
                            d.line([(x+(u-x)*s/length,y+(v-y)*s/length)
                                  for s in (i+a,min(length,i+b))],fill='#53646f',width=2)
        image.save(APP/IMAGE)


def build(course):
    item=Lesson();item.teach();scene,task=item.exports()
    write_json(APP/SCENE,scene);item.clean_image()
    course['scenes'][SID]=SCENE
    course['tasks']=[t for t in course['tasks'] if t['id']!=ID]+[task]
    print(task['title'],sum(len(g['beats']) for g in item.groups),'beats',flush=True)
    return {SID:scene}


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--source',type=Path)
    raw=args.parse_args().source
    if raw:
        if SOURCE.exists() and SOURCE.read_bytes()!=raw.read_bytes():
            raise SystemExit('Existing archive differs; preserve it for review.')
        if not SOURCE.exists():
            SOURCE.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(raw,SOURCE)
    data=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(data);write_json(CHAPTER,data)
    from build_navigation import build as publish
    publish()
