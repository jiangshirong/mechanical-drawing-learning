"""Printed exercise 4-4, parts 2–4. Coordinates follow the undimensioned views."""
import json
from hashlib import sha256
from math import pi

from build_cut_extra import ProjectionLesson
from course_construction import pose
from course_geometry import APP, ROOT, CrossSection, Manifold, Scene, add_body, circle, cylinder, write_json

SOURCE = ROOT/'学习资料/补充题/组合体补线4-4/原始照片.jpg'
CHAPTER = APP/'模型/course/combination.json'
TASK = '补画三视图中所缺少的图线。'
NAMES = {2:'带斜槽的孔座',3:'双耳底座',4:'带孔耳板的斜面座'}


def block(x0,x1,y0,y1,z0,z1):
    return Manifold.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))


def prism_xz(profile,y0,y1):
    return CrossSection([profile]).extrude(y1-y0).rotate((90,0,0)).translate((0,y1,0))


def d_end(left,center,r,z0,z1):
    return block(left,center,-r,r,z0,z1)+cylinder(r,z1-z0,centre=(center,0,z0))


def box2(x0,y0,x1,y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]


class Exercise(ProjectionLesson):
    def __init__(self,part):
        self.part=part
        self.id=f'combination-4-4-{part}'
        self.sid=self.id.replace('-','_')
        self.image=f'assets/course_sources/{self.id}-clean.png'
        self.s=Scene(self.sid,views=('front',))
        self.groups,self.guides=[],[]
        self.camera=dict(yaw=-.67,pitch=.46)
        self.origins=dict(front=(-50,0),top=(-50,45),side=(27,0))
        self.s.data['provenance']=dict(kind='user_supplied_supplement',units='teaching_units',
            source=SOURCE.relative_to(ROOT).as_posix(),sha256=sha256(SOURCE.read_bytes()).hexdigest(),
            note='按印刷三视图比例重绘，未注尺寸。')

    def given(self,key,view,points,style='solid'):
        return self.ink('given_'+key,[view(*p) for p in points],given=True,style=style)

    def axis(self,view,x,y,dx,dy,key):
        self.given(key,view,[(x-dx,y-dy),(x+dx,y+dy)],'axis')

    def answer(self,key,view,points,style='solid'):
        return self.ink('result_'+key,[view(*p) for p in points],style=style)

    def level(self,key,x,z,y):
        return self.guide(key,self.f(x,z),self.w(y,z))

    def begin(self,body):
        assert body.volume()>0 and len(body.decompose())==1
        add_body(self.s,'body',body,project_views=False)
        self.s.entity('names',labels=[dict(view='front',at=pos,text=label,size=16,fixed=True,background=False)
            for pos,label in [([-87,-48],'正面'),([1,-48],'左侧'),([-87,21],'水平')]],ink='63757b')
        self.group('read','读已知图线')
        self.beat('question',TASK,kind='problem',anchor=['given_front'])

    def depths(self,x,half,z):
        """Show the actual transfer of both side positions before drawing the edges."""
        p=self.turn(0)
        a=self.guide('miter_horizontal',self.t(x,0),p)
        b=self.guide('miter_vertical',self.w(0,0),p)
        line=self.ink('miter',[self.turn(-21),self.turn(21)],guide=True)
        self.chain('miter','延长俯视和左视的对称中心线，过交点画 45° 转向线。',[[a,b],[line]],final_hide=[a,b])
        self.transfer_pair('slot',x,half,z)

    def transfer_pair(self,key,x,half,z):
        first=[];second=[]
        for i,y in enumerate((-half,half)):
            pivot=self.turn(y)
            first.append(self.guide(f'{key}_across_{i}',self.t(x,y),pivot))
            second.append(self.guide(f'{key}_up_{i}',pivot,self.w(y,z+3)))
        self.chain(key+'-width','从俯视图的两侧边向右引线，经 45° 线转向上，定出左视位置。',
                   [first,second],final_hide=first)
        self.depth_guides=second

    def fork(self):
        f,t,w=self.f,self.t,self.w
        r,h,H=17,13,39
        self.given('front',f,[(-30,0),(31,0),(31,H),(-3,H),(-3,h),(-30,h),(-30,0)])
        self.given('slope',f,[(-30,0),(-14,h)],'dashed')
        self.given('plan',t,[(-3,-r),(-30,-r),(-30,-7),(-14,-7),(-14,7),(-30,7),(-30,r),(14,r)])
        self.given('top_back',t,[(-3,-r),(14,-r)])
        self.given('top_round',t,circle(r,(14,0),start=-pi/2,end=pi/2))
        self.given('step',t,[(-3,-r),(-3,r)])
        self.given('hole',t,circle(11.5,(14,0)))
        self.given('side',w,box2(-r,0,r,H))
        for i,s in enumerate((-1,1)):
            self.given(f'f_bore{i}',f,[(14+s*11.5,0),(14+s*11.5,H)],'dashed')
            self.given(f's_bore{i}',w,[(s*11.5,0),(s*11.5,H)],'dashed')
        self.axes(14)
        cut=prism_xz([(-30,0),(-14,h),(-14,h+1),(-31,h+1),(-31,0)],-7,7)
        body=(block(-30,-3,-r,r,0,h)+d_end(-3,14,r,0,H))-cut-cylinder(11.5,H+2,centre=(14,0,-1))
        self.begin(body)
        self.beat('read','正视图左下的斜虚线是槽底。沿两侧的叉齿向里看，能看到这块斜面。',anchor=['given_slope'])
        self.group('plan','补俯视图')
        guide=self.guide('toe_drop',f(-30,0),t(-30,-7))
        toe=self.answer('ramp_toe',t,[(-30,-7),(-30,7)])
        self.chain('toe','斜槽底端与两叉齿端面对齐。从正视图向下对正，补出俯视槽口两端之间的实线。',[[guide],[toe]],final_hide=[guide])
        self.group('side','补左视图')
        self.depths(-14,7,h)
        guide=self.level('height',-3,h,-r)
        ledge=self.answer('ledge',w,[(-r,h),(r,h)])
        self.chain('ledge','从正视图引出台阶高度。左视两侧是叉齿顶边，中间是斜槽的上端，连成一条实线。',[[guide],[ledge]],final_hide=[guide])
        sides=[self.answer('fork'+str(i),w,[(y,0),(y,h)]) for i,y in enumerate((-7,7))]
        self.chain('edges','两条槽边从底边升到台阶线，分别画实线。',[sides],final_hide=self.depth_guides)

    def axes(self,x):
        self.axis(self.f,x,19,0,24,'front_axis')
        self.axis(self.t,x,0,0,21,'top_axis')
        self.axis(self.t,0,0,38,0,'top_mid')
        self.axis(self.w,0,19,0,24,'side_axis')

    def ears(self):
        f,t,w=self.f,self.t,self.w
        self.given('front',f,[(-32,0),(32,0),(32,11),(22,11),(22,37),(11,37),(11,19),(-11,19),(-11,37),(-22,37),(-22,11),(-32,11),(-32,0)])
        self.given('side',w,[(-16,0),(16,0),(16,11),(9,11),(9,37),(-9,37),(-9,11),(-16,11),(-16,0)])
        self.given('base',t,box2(-32,-16,32,16))
        self.given('tower',t,box2(-22,-9,22,9))
        self.axes(0)
        self.begin(block(-32,32,-16,16,0,11)+block(-22,22,-9,9,11,37)-block(-11,11,-10,10,19,38))
        self.group('plan','补俯视图')
        for i,x in enumerate((-11,11)):
            g=self.guide('drop'+str(i),f(x,19),t(x,-9))
            line=self.answer('groove'+str(i),t,[(x,-9),(x,9)])
            self.chain('groove'+str(i),'从正视图槽壁向下对正，在凸台前后边之间画实线。' if i==0 else '另一侧槽壁同样对正，补第二条实线。',[[g],[line]],final_hide=[g])
        self.group('elevation','补正视与左视')
        for key,view,half in [('front',f,22),('side',w,9)]:
            line=self.answer(key+'_base',view,[(-half,11),(half,11)])
            self.beat(key+'-ledge','底板伸出凸台，正视可见的上边中段也要连通。' if key=='front' else '左视也能看到底板上边，把中段补齐。',[line])
        g=self.level('floor_height',11,19,-9)
        line=self.answer('hidden_floor',w,[(-9,19),(9,19)],'dashed')
        self.chain('hidden','从槽底引等高线。左耳挡住槽底，在凸台两侧之间画虚线。',[[g],[line]],final_hide=[g])

    def sloped(self):
        f,t,w=self.f,self.t,self.w
        high=41
        inner=13+13*28/23
        profile=[(-32,0),(7,0),(7,high),(-9,high),(-32,13)]
        self.given('front',f,profile+[profile[0]])
        self.given('tab',f,[(7,high),(32,high),(32,33),(7,33)])
        self.given('slot',f,[(-19,0),(-19,inner)],'dashed')
        for i,x in enumerate((18,28)):
            self.given('bore'+str(i),f,[(x,33),(x,high)],'dashed')
        self.given('plan',t,[(23,-9),(7,-9),(7,-18),(-32,-18),(-32,-8),(-19,-8),(-19,8),(-32,8),(-32,18),(7,18),(7,9),(23,9)])
        self.given('round',t,circle(9,(23,0),start=-pi/2,end=pi/2))
        self.given('hole',t,circle(5,(23,0)))
        self.given('side',w,box2(-18,0,18,high))
        self.axis(f,23,37,0,7,'tab_axis')
        self.axis(t,23,0,0,12,'hole_axis')
        self.axis(t,0,0,38,0,'top_mid')
        self.axis(w,0,20,0,25,'side_axis')
        body=prism_xz(profile,-18,18)-block(-33,-19,-8,8,-1,42)
        body+=d_end(7,23,9,33,41)-cylinder(5,10,centre=(23,0,32))
        self.begin(body)
        self.group('slope','补斜面和槽')
        g=self.guide('drop',f(-9,high),t(-9,-18))
        line=self.answer('crest',t,[(-9,-18),(-9,18)])
        self.chain('crest','斜面接到平顶处有一条棱。从正视折点向下对正，横跨俯视图画实线。',[[g],[line]],final_hide=[g])
        self.depths(-19,8,inner)
        g=self.level('low',-32,13,-18)
        edges=[self.answer('low'+str(i),w,[(a,13),(b,13)]) for i,(a,b) in enumerate([(-18,-8),(8,18)])]
        self.chain('low','从斜面低端引等高线。中间开槽，只画两侧留下的短边。',[[g],edges],final_hide=[g])
        g=self.level('inner',-19,inner,-8)
        rim=self.answer('slot_top',w,[(-8,inner),(8,inner)])
        sides=[self.answer('slot_wall'+str(i),w,[(y,inner),(y,0)]) for i,y in enumerate((-8,8))]
        self.chain('slot','槽内端更高。取正视虚线与斜边的交点高度，连槽口横边，再向下补两条竖边。',[[g],[rim],sides],final_hide=[g,*self.depth_guides])
        self.group('tab','补被遮住的耳板')
        self.transfer_pair('tab',23,9,high)
        g=self.level('underside',32,33,9)
        line=self.answer('tab_outline',w,[(-9,high),(-9,33),(9,33),(9,high)],'dashed')
        self.chain('outline','从正视图取耳板底面高度。耳板在座体后面，两侧和底边都画虚线。',[[g],[line]],final_hide=[g,*self.depth_guides])
        self.transfer_pair('bore',23,5,high)
        lines=[self.answer('bore'+str(i),w,[(y,33),(y,high)],'dashed') for i,y in enumerate((-5,5))]
        self.chain('bore','通孔只穿过耳板厚度，两条孔壁虚线画到耳板底边。',[lines],final_hide=self.depth_guides)

    def make(self):
        {2:self.fork,3:self.ears,4:self.sloped}[self.part]()
        self.beat('clean','三视图补全。',hide=list(dict.fromkeys(self.guides)),anchor=[])
        initial=dict(scene=self.sid,parts={k:pose() for k,e in self.s.data['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup']=initial
        title=f'4-4（{self.part}）{NAMES[self.part]}'
        self.clean_image(TASK,size=(1240,920),origin=(570,470),title=title+'  '+TASK)
        task=dict(id=self.id,title=title,statement=TASK,source_questions=[],source_image=self.image,
                  lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))
        return self.s.data,task


def build(course):
    scenes={}
    for part in (2,3,4):
        ex=Exercise(part)
        scene,task=ex.make()
        path=f'assets/course_scenes/{ex.sid}.json'
        write_json(APP/path,scene)
        course['scenes'][ex.sid]=path
        course['tasks']=[t for t in course['tasks'] if t['id']!=ex.id]+[task]
        scenes[ex.sid]=scene
    return scenes


if __name__=='__main__':
    course=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(course)
    write_json(CHAPTER,course)
    from build_navigation import build as publish
    publish()
