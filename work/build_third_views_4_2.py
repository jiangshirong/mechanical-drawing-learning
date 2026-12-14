"""Complete the three selected views in printed exercise 4-2."""
import json
from hashlib import sha256
from math import pi

from build_missing_lines_4_4 import block, box2, prism_xz
from build_third_views_4_1 import Exercise as ThirdView
from course_construction import pose
from course_geometry import APP, ROOT, Manifold, Scene, add_body, circle, cylinder, write_json

SOURCE=ROOT/'学习资料/补充题/组合体补第三视图4-2/原始照片.jpg'
CHAPTER=APP/'模型/course/combination.json'
NAMES=['半圆槽台阶座','五边形斜顶台阶','斜顶开槽块']


class Exercise(ThirdView):
    def __init__(self,part):
        self.part=part
        self.id=f'combination-4-2-{part}'
        self.sid=self.id.replace('-','_')
        self.title=f'4-2（{part}）{NAMES[part-1]}'
        self.image=f'assets/course_sources/{self.id}-clean.png'
        self.statement='补画左视图。' if part==2 else '补画俯视图。'
        self.s=Scene(self.sid,views=('front',))
        self.groups,self.guides=[],[]
        self.origins=dict(front=(-49,0),top=(-49,54),side=(44,0))
        self.camera=dict(yaw=-.79,pitch=.48)
        self.s.data['provenance']=dict(kind='user_supplied_supplement',units='teaching_units',
            source=SOURCE.relative_to(ROOT).as_posix(),sha256=sha256(SOURCE.read_bytes()).hexdigest(),
            note='按未注尺寸的印刷线重建，坐标表示题图比例。')

    def start(self,body,l,b,h):
        self.body=body
        assert body.volume()>0 and len(body.decompose())==1
        add_body(self.s,'body',body,project_views=False)
        f,t,w=self.f,self.t,self.w
        self.s.entity('names',labels=[dict(view='front',at=p,text=n,size=15,fixed=True,background=False)
            for n,p in [('主视',f(-l,h+6)),('左视',w(-b,h+6)),('俯视',t(-l,-b-5))]],ink='63757b')
        self.group('place','读已知图，定位置')
        self.beat('given',self.statement,kind='problem',anchor=['given_front'])

    def miter(self,d,top_start,side_start,text):
        k=self.turn(d)
        a=self.guide('datum_h',top_start,k)
        b=self.guide('datum_v',side_start,k)
        self.chain('datum',text,[[a],[b],[self.dots('pivot',k)]])
        ends=[self.ink('miter_'+str(i),[k,self.turn(limit)],guide=True)
              for i,limit in enumerate([-26,26]) if abs(limit-d)>1]
        self.chain('turn','用三角尺过交点画 45° 转向线，俯视的前后距离就能转到左视。',[[e] for e in ends],
                   final_hide=[a,b,'pivot'])

    def plan_lines(self,key,values,z,x0,x1,text,style='solid'):
        transfers=[self.depth_to_plan(key+str(i),y,z,x0) for i,y in enumerate(values)]
        edges=[self.edge(key+str(i),[self.t(x0,y),self.t(x1,y)],style) for i,y in enumerate(values)]
        self.construct(key,text,[[p[0] for p in transfers],[p[1] for p in transfers]],edges)

    def saddle(self):
        f,t,w=self.f,self.t,self.w
        l,b,h,step=34,24,41,12
        self.given('front',f,[(-l,0),(l,0),(l,h),(step,h),(step,19),(-l,19),(-l,0)])
        self.given('neck',f,[(-l,9),(l,9)])
        self.given('groove',f,[(step,32),(l,32)],'dashed')
        profile=[(-b,h),(-b,9),(-13,9),(-20,0),(20,0),(13,9),(b,9),(b,h),(9,h)]
        arc=circle(9,(0,h),start=pi,end=2*pi)
        self.given('side',w,profile+list(reversed(arc))+[(-b,h)])
        self.given('shoulder',w,[(-b,19),(b,19)])
        self.given('axis',w,[(0,-7),(0,h+4)],'axis')
        self.given('arc_center',w,[(-7,h),(7,h)],'axis')
        foot=Manifold.hull_points([(x,y,z) for x in (-l,l) for half,z in [(20,0),(13,9)] for y in (-half,half)])
        body=foot+block(-l,l,-b,b,9,19)+block(step,l,-b,b,19,h)
        self.start(body-cylinder(9,l-step+2,'x',(step-1,0,h)),l,b,h)
        g=self.guide('align',f(l,0),t(l,-b))
        self.chain('locate','从主视右端向下引，留出间距，选俯视图右上角。',[[g],[self.dots('corner',t(l,-b))]])
        self.miter(-b,t(l,-b),w(-b,9),'从所选角点向右、从左视图左边向下，两线相交。')
        far=self.depth_to_plan('front_edge',b,9,-l)
        left=self.guide('align_left',f(-l,0),t(-l,b))
        self.construct('frame','左视图右边转出俯视前边，主视左端定左边。连成外框。',
                       [[far[0]],[far[1],left]],[self.edge('frame',[t(*p) for p in box2(-l,-b,l,b)])])
        self.group('upper','画台阶和槽口')
        drop=self.guide('ledge_x',f(step,19),t(step,b))
        self.construct('ledge','主视台阶向下对正，横贯俯视外框画出台阶边。',[[drop]],
                       [self.edge('ledge',[t(step,-b),t(step,b)])])
        self.plan_lines('mouth',[-9,9],h,step,l,'左视半圆的两个端点转到俯视。槽只开在右边高台上，两条实线画到右端。')
        self.plan_lines('axis',[0],h,-l-3,l+3,'从半圆圆心转出俯视的对称中心线。','axis')
        self.group('under','画底部遮住的棱')
        self.camera=dict(yaw=-.86,pitch=-.54)
        self.beat('underneath','从底下看，底座两侧各有一块斜面。每块斜面的上下两条长棱都要投到俯视图。',anchor=['given_side'])
        self.camera=dict(yaw=0.,pitch=pi/2)
        self.plan_lines('neck',[-13,13],9,-l,l,'左视底部两条斜边的上端转到俯视。上面的台面挡住细颈，沿全长画虚线。','dashed')
        self.plan_lines('heel',[-20,20],0,-l,l,'斜边的两个下端更靠外，同样转出位置，再画一对虚线。','dashed')

    def pentagon(self):
        f,t,w=self.f,self.t,self.w
        tip,wide,step,end=-20,-5,10,20
        b,d,e=21,16.2,13
        lo,high,h=12,25,35
        mid=(lo+high)/2
        plan=[(tip,0),(wide,-b),(end,-e),(end,e),(wide,b)]
        front=[(tip,0),(end,0),(end,h),(step,h),(step,high),(tip,lo)]
        self.given('front',f,front+[front[0]])
        self.given('bend',f,[(wide,0),(wide,mid)])
        self.given('top',t,plan+[plan[0]])
        self.given('step',t,[(step,-d),(step,d)])
        self.given('axis',t,[(tip-7,0),(end+7,0)],'axis')
        self.given('side_axis',w,[(0,-4),(0,h+4)],'axis')
        for z in [0,h]:self.given('cross'+str(z),w,[(-12,z),(12,z)],'axis')
        prism=Manifold.hull_points([(x,y,z) for x,y in plan for z in (0,h)])
        self.start(prism^prism_xz(front,-b-1,b+1),20,b,h)
        self.miter(0,t(end,0),w(0,0),'右侧两个十字已定底高和中心。延长俯视中心线，与左视中心线的下引线相交。')
        self.group('rise','从左端向台阶逐点投影')
        def locate(name,x,ds,z,text):
            pairs=[self.transfer(name+str(i),t(x,y),y,z) for i,y in enumerate(ds)]
            level=self.guide(name+'_level',f(x,z),w(max(ds)+2,z))
            marks=self.dots(name+'_marks',*[w(y,z) for y in ds])
            self.construct(name,text,[[a for a,_ in pairs],[b1 for _,b1 in pairs],[level]],[marks])
        locate('tip',tip,[0],lo,'俯视尖角在中心线上。主视斜边最低点向右引，与左视中心线相交，得到尖角的顶点。')
        locate('broad',wide,[-b,b],mid,'俯视最宽的一对角分别转向上。主视中间竖棱的顶端给出它们的高度。')
        def edges(name,segments,style='solid'):
            return [self.edge(name+str(i),[w(*p) for p in seg],style) for i,seg in enumerate(segments)]
        self.beat('nose','最宽两点各连中央尖角，再把三条竖棱连到底边。',edges('nose',[
            [(-b,mid),(0,lo),(b,mid)],*[[(y,z),(y,0)] for y,z in [(-b,mid),(0,lo),(b,mid)]],[(-b,0),(b,0)]]))
        locate('step',step,[-d,d],high,'俯视台阶横线的两端转向上，用主视斜面最高点的高度定位。')
        self.beat('slope','同侧两点相连，画斜面的两条侧边；再连接台阶下沿。',edges('slope',[
            [(-b,mid),(-d,high),(d,high),(b,mid)]]))
        self.group('back','画高台和背棱')
        level=self.guide('high_line',f(end,h),w(d,h))
        self.construct('cap','从两端竖起，到上方十字的高度封顶。',[[level]],edges('cap',[[(-d,high),(-d,h),(d,h),(d,high)]]))
        self.camera=dict(yaw=1.0,pitch=.40)
        locate('rear',end,[-e,e],0,'俯视最右端的两个角转到底边，定出背后两条竖棱的位置。')
        self.camera=dict(yaw=-pi/2,pitch=0.)
        self.beat('hidden','从左看，后端面被前面的实体遮住。两条背棱从底到顶画虚线。',edges('back',[[(-e,0),(-e,h)],[(e,0),(e,h)]],'dashed'))

    def wedge(self):
        f,t,w=self.f,self.t,self.w
        l,b,h=25,20,38
        crest,low,floor=-.5,13.5,25.5
        cap,slot=9.5,4.6
        def half(z):return b+(cap-b)*z/h
        start=-l+(crest+l)*(floor-low)/(h-low)
        front=[(-l,0),(l,0),(l,h),(crest,h),(-l,low)]
        self.given('front',f,front+[front[0]])
        self.given('floor',f,[(start,floor),(l,floor)],'dashed')
        self.given('side',w,[(-b,0),(b,0),(cap,h),(slot,h),(slot,floor),(-slot,floor),
                            (-slot,h),(-cap,h),(-b,0)])
        self.given('low',w,[(-half(low),low),(half(low),low)])
        self.given('frame',t,box2(-l,-b,l,b))
        taper=Manifold.hull_points([(x,y,z) for x in (-l,l) for wide,z in [(b,0),(cap,h)] for y in (-wide,wide)])
        body=(taper^prism_xz(front,-b-1,b+1))-block(-l-1,l+1,-slot,slot,floor,h+1)
        self.start(body,l,b,h)
        self.miter(-b,t(l,-b),w(-b,0),'俯视外框已给。从右上角向右引，左视底边左端向下引，确定转向线起点。')
        self.group('roof','画两侧棱和顶面')
        for key,x,z,width,text in [('toe',-l,low,half(low),'左视横边两端转回俯视，与外框左边相交，得到斜面低端的两角。'),
                                  ('crest',crest,h,cap,'左视顶面最外两角定前后位置。主视斜边顶端向下对正，求出斜面高端的两角。')]:
            pairs=[self.depth_to_plan(key+str(i),y,z,x) for i,y in enumerate([-width,width])]
            stages=[[p[0] for p in pairs],[p[1] for p in pairs]]
            if key=='crest':stages.append([self.guide('crest_x',f(x,z),t(x,width))])
            self.construct(key,text,stages,[self.dots(key+'_marks',t(x,-width),t(x,width))])
        flanks=[self.edge('flank'+str(s),[t(-l,s*half(low)),t(crest,s*cap),t(l,s*cap)]) for s in [-1,1]]
        self.beat('flanks','同侧两角相连，画斜棱。过高端沿长度方向画到右端，得到平顶的两条外边。',flanks)
        self.group('slot','确定槽的起点')
        gx=self.guide('floor_x',f(start,floor),t(start,slot))
        transfers=[self.depth_to_plan('wall'+str(i),y,floor,start) for i,y in enumerate([-slot,slot])]
        self.construct('floor','主视虚线碰到斜边处，就是槽底起点。向下引，再从左视槽壁转来两条线，求出槽底的两个角。',
                       [[gx],[p[0] for p in transfers],[p[1] for p in transfers]],
                       [self.dots('bottom_marks',t(start,-slot),t(start,slot))])
        self.beat('slot','槽口向上敞开。连接两个底角，再各自向右画到端面，三段都用实线。',
                  [self.edge('slot',[t(l,-slot),t(start,-slot),t(start,slot),t(l,slot)])])
        self.beat('break','在斜面高端，只连接两侧保留的顶面，槽口中间留空。',
                  [self.edge('lip'+str(s),[t(crest,s*slot),t(crest,s*cap)]) for s in [-1,1]])

    def export(self):
        [self.saddle,self.pentagon,self.wedge][self.part-1]()
        self.camera=dict(yaw=-.79,pitch=.48)
        self.beat('clean','擦去辅助线。',hide=self.guides,anchor=[])
        initial=dict(scene=self.sid,parts={k:pose() for k,e in self.s.data['entities'].items() if e['initial']})
        self.groups[0]['beats'][0]['setup']=initial
        self.clean_image(self.statement,size=(1260,1110),origin=(558,515),title=self.title+'   '+self.statement)
        return dict(id=self.id,title=self.title,statement=self.statement,source_questions=[],source_image=self.image,
                    lesson=dict(id=self.id,initial=initial,groups=self.groups,characters_per_second=16,busy_policy='finish'))


def build(course):
    scenes={}
    for part in (1,2,3):
        item=Exercise(part)
        task=item.export()
        file=f'assets/course_scenes/{item.sid}.json'
        write_json(APP/file,item.s.data)
        course['scenes'][item.sid]=file
        scenes[item.sid]=item.s.data
        course['tasks']=[row for row in course['tasks'] if row['id']!=item.id]+[task]
    return scenes


if __name__=='__main__':
    chapter=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(chapter)
    write_json(CHAPTER,chapter)
    from build_navigation import build as publish
    publish()
