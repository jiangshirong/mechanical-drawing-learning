"""Place and construct three aligned views from the two uploaded axonometrics."""
import json
from hashlib import sha256
from math import pi

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from axonometric_supports import drawing, support
from build_cut_extra import ProjectionLesson
from course_construction import pose
from course_geometry import APP, ROOT, Scene, add_body, path, write_json

ARCHIVE=ROOT/'学习资料/补充题/组合体由轴测图画三视图'
CHAPTER=APP/'模型/course/combination.json'
TITLES={2:'4-3（2）开槽斜座 · 画三视图',3:'4-3（3）带孔支座 · 画三视图'}
FRONT=dict(yaw=0.,pitch=0.)


def reference(part,source):
    picture=Image.open(source)
    if part==2:picture=picture.transpose(Image.Transpose.ROTATE_90)
    crop=picture.crop((902,573,1401,991) if part==2 else (820,481,1410,1010)).convert('L')
    bg=np.asarray(crop.filter(ImageFilter.GaussianBlur(13)),dtype=float)
    gray=np.asarray(crop,dtype=float)
    clean=Image.fromarray(np.uint8(np.clip(255-2.1*np.maximum(0,bg-gray-3),0,255)))
    # Mask only the QR code, after levelling the uneven illumination.
    ImageDraw.Draw(clean).rectangle((419,344,499,418) if part==2 else (543,455,590,529),fill=255)
    file=f'assets/course_sources/axonometric-support-{part}.png'
    clean.save(APP/file)
    return file,clean.width/clean.height


class DrawingLesson(ProjectionLesson):
    def __init__(self,part):
        self.part=part
        self.id='combination'
        self.key=f'axonometric-{part}'
        self.sid=f'combination_axonometric_{part}'
        self.s=Scene(self.sid,views=('front',))
        self.origins={'front':(-47,0),'top':(-47,52),'side':(44,0)}
        self.groups,self.guides=[],[]
        self.camera=dict(yaw=-.77,pitch=.60)
        self.group(self.key,TITLES[part])
        source=ARCHIVE/f'原图{part}.jpg'
        file,ratio=reference(part,source)
        self.s.data['provenance']=dict(kind='user_supplied_supplement',units='mm',
            source=source.relative_to(ROOT).as_posix(),sha256=sha256(source.read_bytes()).hexdigest(),
            note='沿印刷箭头取主视。' if part==2 else '照片未见主视箭头，本例面向横孔，背部按可见结构及对称筋板重建。')
        body,owners=support(part)
        add_body(self.s,'body',body,project_views=False)
        self.s.entity('reference',image=file,rect=[-67,-54,134,134/ratio],ink='263747',visible=True)
        self.linework=drawing(part,body,owners)
        self.undrawn={(v,n,style) for v,groups in self.linework.items()
                      for (n,style),paths in groups.items() if paths}
        self.L,self.B,self.H,self.T=(84,34,37,10) if part==2 else (60,32,40,9)
        self.s.data['parameters']=dict(view_origins=self.origins,base_length=self.L,base_width=self.B,
            height=self.H,base_thickness=self.T,principal_direction=[0,1,0],left_direction=[1,0,0],
            mounting_centres=[[-25,0],[25,0]] if part==2 else [[x,y] for x in (-24,24) for y in (-10,10)])
        self.s.data['parameters'].update(dict(end_radius=17,slot_width=12,slot_depth=12,top_depth=15,
            riser_width=30,plate_bore=12) if part==2 else dict(corner_radius=6,sleeve_diameter=30,
            sleeve_bore=11,counterbore=[18,5],ear_radius=10,pin_diameter=11,pin_height=17,
            front_ear_offset=20,rib_thickness=6,rib_height=24,plate_bore=7))
        self.s.data['parameters']['scale']=[1,1]
        self.s.data['constraints']=['第一角画法','三幅图比例 1∶1','视图间隔是布图选择']

    def last(self):return self.groups[0]['beats'][-1]

    def label(self,key,text,at):
        return self.s.entity(key,visible=False,ink='536c73',
            labels=[dict(view='front',text=text,at=at,size=15,background=False,fixed=True)])

    def axis(self,key,a,b):
        return self.s.entity(key,visible=False,ink='586a74',paths={'front':[path([a,b],'axis',width=1.)]})

    def lines(self,view,names,style='solid'):
        keys=[]
        ox,oy=self.origins[view]
        for name in names.split():
            family=(view,name,style)
            if family not in self.undrawn:continue
            self.undrawn.remove(family)
            paths=self.linework[view][name,style]
            for i,points in enumerate(paths):
                keys.append(self.ink(f'{view}_{name}_{style}_{i}',[[ox+x,oy+y] for x,y in points],style=style))
        return keys

    def trace(self,key,text,stages,clear=(),anchor=None):
        stages=[s for s in stages if s]
        assert stages,key
        self.chain(key,text,stages,final_hide=clear,anchor=anchor or stages[-1])
        self.last()['focus']=[]
        self.last()['display_layout']='paper'
        self.last()['action']['duration']=min(5.,max(1.8,self.last()['action']['duration']))

    def place_views(self):
        half_length=self.L/2
        rear=-self.B/2
        front=self.B/2 if self.part==2 else 20
        span=int(front-rear)
        boxes=[('front','主视',self.f(-half_length,self.H),self.f(half_length,0),self.L,self.H),
               ('top','俯视',self.t(-half_length,rear),self.t(half_length,front),self.L,span),
               ('side','左视',self.w(rear,self.H),self.w(front,0),span,self.H)]
        stages=[]
        for key,name,(x,y),(u,v),width,height in boxes:
            outline=self.ink('layout_'+key,[[x,y],[u,y],[u,v],[x,v],[x,y]],guide=True,style='dashed')
            title=self.label('layout_name_'+key,f'{name} {width}×{height}',[x+2,(y+v)/2])
            stages.extend([[outline],[title]])
        self.trace('layout','先在空白处排三个框。主视放左上，俯视在它正下方，左视在它正右方。框间留空，能放下三图即可。',stages)
        self.last()['setup']=dict(view_box=[-97,-55,173,139],parts={'reference':pose(0)})
        return [key for stage in stages for key in stage]

    def teach(self):
        two=self.part==2
        f,t,w=self.f,self.t,self.w
        L,B,H,T=self.L/2,self.B/2,self.H,self.T
        self.beat('reference','根据右下角的立体轴测图，用1:1比例画出立体的三视图。',kind='problem',anchor=['reference'])
        self.last()['setup']=dict(scene=self.sid,view_box=[-69,-56,138,138],
                                 parts={'body':pose(),'reference':pose()})
        self.camera=FRONT
        self.beat('direction','沿图右下箭头看向斜面，槽口朝上。这个方向就是主视方向。' if two else
                  '这里选正对横孔的一面作主视。孔口呈圆，两边的斜筋也能看清。',anchor=['body'])
        self.camera=dict(yaw=-.77,pitch=.60)
        self.beat('size','先算三图要占多大。全长是 50＋17＋17＝84，前后宽 34，总高是 10＋27＝37。' if two else
                  '先看最大尺寸。全长 60，总高 40。中心到后边是 32 的一半，到凸耳前端是 20，前后共 36。',anchor=['reference'])
        boxes=self.place_views()
        self.beat('origin','从主视框的底边中点起笔，轻画底边基准和竖中心线。',
                  [self.guide('datum',f(-L-2,0),f(L+2,0)),self.axis('front_axis',f(0,-2),f(0,H+3)),
                   self.label('name_front','主视图',f(-L,H+4))],anchor=['datum'])
        self.last()['action']['parts'].update({key:pose(0) for key in boxes})
        self.last()['display_layout']='paper'
        rim=[self.dots('front_limits',f(-L,0),f(L,0))]
        self.trace('base-size','两圆心相距 50，两端各加 17，底板总长 84。从中点各取 42，向上画厚 10。' if two else
                   '底板长 60，从中线向两边各取 30，向上画厚 9。正面凸耳挡住中段上边。',[
                   rim,self.lines('front','plate')],clear=['front_limits','datum'])
        if two:
            self.trace('fork','底板上量高 27。居中取宽 30，再从顶边向下量 12，画宽 12 的槽口。',
                       [self.lines('front','riser'),self.lines('front','slot')])
        else:
            c=self.dots('pin_center',f(0,17))
            level=self.axis('pin_axis',f(-13,17),f(13,17))
            self.trace('sleeve','总高 40，圆筒外径 30。先画筒的上边和侧边，再连两侧斜筋。',[
                       self.lines('front','sleeve'),self.lines('front','rib')])
            self.trace('ear','从底边量高 17 定横孔中心。以它为圆心画 Ø11 孔和 R10 耳顶，再接两侧直边。',
                       [[level,c],self.lines('front','pin'),self.lines('front','ear')],clear=[c])

        self.camera=dict(yaw=0.,pitch=pi/2)
        self.beat('look-down','从正上方看，两只安装孔呈圆。把这个方向画在主视图下方。' if two else
                  '从正上方看，能看见筒口和四个安装孔。把这个方向画在主视图下方。',anchor=['body'])
        # Establish the top view from independent length and depth constraints.
        drop=[self.guide('length_'+str(i),f(x,0),t(x,B+2)) for i,x in enumerate((-L,L))]
        plan_axes=[self.axis('plan_x',t(-L-3,0),t(L+3,0)),self.axis('plan_y',t(0,-B-3),t(0,B+5))]
        self.trace('place-top','俯视图放在主视图正下方。左右端点向下引，在留白处选俯视中心横线。',[
                   [self.label('name_top','俯视图',t(-L,-B-3))],drop,plan_axes],anchor=plan_axes)
        self.trace('plan-plate','在中心横线上定两个圆心，间距 50。以 R17 画两端半圆，连接上下公切线。' if two else
                   '底板宽 32，中心线前后各量 16。画 60 × 32 的外框，四角用 R6 圆弧相接。',[
                    [self.dots('plan_plate_marks',*[t(x,y) for x,y in
                        ([(-25,0),(25,0)] if two else [(0,-B),(0,B)])])],
                    self.lines('top','plate')],clear=drop+['plan_plate_marks'])
        centers=self.s.data['parameters']['mounting_centres']
        crosses=[]
        for i,(x,y) in enumerate(centers):
            h=8 if two else 5
            crosses.append(self.axis(f'hole_v{i}',t(x,y-h),t(x,y+h)))
            if not two:crosses.append(self.axis(f'hole_h{i}',t(x-h,y),t(x+h,y)))
        self.trace('mounts','两端半圆的圆心也是通孔中心，各画 Ø12 的圆。' if two else
                   '四孔中心沿长度相距 48，沿宽度相距 20。从中心线分别量 24 和 10，各画 Ø7 的圆。',
                   [crosses,self.lines('top','holes')])
        if two:
            g=[self.guide('fork_down'+str(i),f(x,25),t(x,-B)) for i,x in enumerate((-6,6))]
            self.trace('plan-fork','从主视槽的两壁向下对正。顶面从后边向前量 15，先画顶面折边。',[
                        g,self.lines('top','riser')],clear=g)
        else:
            self.trace('plan-features','以俯视中心为圆心，依次画 Ø30 外圆、Ø18 沉孔和 Ø11 通孔。',[
                    self.lines('top','sleeve'),self.lines('top','counter'),self.lines('top','bore')])
            ear_guides=[self.guide('ear_down'+str(i),f(x,17),t(x,20)) for i,x in enumerate([-10,10])]
            self.trace('plan-ear','筋宽 6，中心线两侧各取 3。凸耳两边从主视向下引，前端距俯视中心线 20。',[
                    ear_guides,
                    self.lines('top','rib'),self.lines('top','ear')],clear=ear_guides)

        # K is freely placed horizontally. Its height is constrained by the
        # selected plan datum, so transferred depths are already to scale.
        back,front=-B,(B if two else 20)
        self.camera=dict(yaw=-pi/2,pitch=0.)
        self.beat('look-left','从零件左边看，斜面显出斜边。把这个方向画在主视图右边。' if two else
                  '从零件左边看，能看见筋的厚度。把这个方向画在主视图右边。',anchor=['body'])
        height_guides=[self.guide('level_'+str(i),f(L,z),w(front+3,z)) for i,z in enumerate((0,T))]
        self.trace('place-left','左视图放在主视图正右方。底边和底板顶边向右延长，两图的高度齐平。',[
                    [self.label('name_side','左视图',w(back,H+4))],height_guides])
        K=self.turn(0)
        lead=self.guide('lead_K',t(L,0),K)
        miter=[self.ink('diagonal_'+str(i),[K,self.turn(d)],guide=True) for i,d in enumerate([front+3,back-3])]
        self.trace('turn','延长俯视中心横线，在左视图下方选 K。过 K 用三角尺画 45° 斜线，两端延长以便转移深度。',[
                    [lead],[self.dots('K',K),self.label('K_name','K',K)],miter[:1],miter[1:]])
        sides=[]
        for i,(x,depth) in enumerate([(0,back),(0,front)]):
            sides.append(self.transfer(f'depth_{i}',t(x,depth),depth,0))
        self.trace('depth','俯视后边向右到 45° 线，再向上到底线。前边也这样转，得到左视图的左右界。' if two else
                   '分别从俯视底板后边和凸耳前端向右，再沿 45° 线转向上。左视图的最前端比底板多出 4。',[
                    [pair[0] for pair in sides],[pair[1] for pair in sides],
                    [self.dots('side_limits',w(back,0),w(front,0))]])
        clear=[*height_guides,lead,'K','K_name',*miter,'side_limits',*(a for pair in sides for a in pair)]
        self.trace('side-base','按等高线画底板。' if two else '底板前边距中线 16。先画底板，右侧为凸耳留出 4。',[
                    [self.axis('side_axis',w(0,-2),w(0,H+2) if not two else w(0,T+2))],
                    self.lines('side','plate')],clear=clear)
        if two:
            p=self.guide('slope_height',f(15,H),w(-2,H))
            turns=self.transfer('crest',t(15,-2),-2,H)
            self.trace('side-slope','从俯视顶面折边转出前后位置，与主视顶边等高线相交。把这个点连到底板前上角，就是斜边。',[
                    miter,[p],turns[:1],turns[1:],self.lines('side','riser')],clear=[*miter,p,*turns])
            self.trace('slot-level','左看槽底被侧壁遮住。从主视槽底引等高线，到斜边为止画虚线。',[
                    [self.guide('slot_level',f(6,25),w(17,25))],self.lines('side','slot','dashed')],clear=['slot_level'])
            # Derive the last plan corner from the constructed slope, never
            # by reading an unavailable depth from the original dimensioning.
            depth=-(2-19*12/27)
            corner=self.dots('floor_corner',w(depth,25))
            a=self.guide('floor_down',w(depth,25),self.turn(depth))
            b=self.guide('floor_across',self.turn(depth),t(-6,depth))
            self.trace('plan-slot','槽底等高线与斜边相交。从交点向下到 45° 线，再向左转回俯视槽壁，补画槽底边。',[
                    [*miter,corner],[a],[b],self.lines('top','slot')],clear=[*miter,corner,a,b])
        else:
            ear_top=self.guide('ear_height',f(0,27),w(20,27))
            self.trace('side-shapes','筒顶与主视平齐。左看时，近侧的筋显出 6 的厚度，耳板位于筒的前侧。',[
                    self.lines('side','sleeve'),self.lines('side','rib'),[ear_top],self.lines('side','ear')],clear=[ear_top])
        hole_x,hole_y=centers[0]
        radius=6 if two else 3.5
        guides=[self.guide(f'hole_lift{i}',t(x,hole_y),f(x,T)) for i,x in enumerate([hole_x-radius,hole_x+radius])]
        hole_axes=[self.axis(f'mount_front_axis{i}',f(x,-2),f(x,T+2)) for i,x in enumerate(sorted({x for x,y in centers}))]
        self.trace('hidden-mounts','从俯视孔的左右边向上引，在底板厚度内画出孔壁的虚线。',
                   [guides,hole_axes,self.lines('front','holes','dashed')],clear=guides)
        depths=sorted({-y for x,y in centers})
        side_axes=[] if two else [self.axis(f'mount_side_axis{i}',w(d,-2),w(d,T+2)) for i,d in enumerate(depths)]
        transfers=[self.transfer(f'hole_side{i}',t(hole_x,d),d,T) for i,d in enumerate(
                   [depth+sign*radius for depth in depths for sign in (-1,1)])]
        self.trace('side-mounts','把俯视孔的前后两边转到左视。两孔在左视重合，画一组虚线。' if two else
                   '把前后两排孔的边转到左视。同一排的孔重合，每排画一组虚线。',[
                   miter,[pair[0] for pair in transfers],[pair[1] for pair in transfers],side_axes,
                   self.lines('side','holes','dashed')],clear=[*miter,*(k for pair in transfers for k in pair)])
        if not two:
            self.trace('bores','从筒顶向下量 5，定沉孔台阶。主视和左视中的孔壁被挡住，画虚线。',[
                    self.lines('front','counter bore','dashed'),self.lines('side','counter bore','dashed')])
            self.trace('cross-bore','横孔贯穿筒壁。左视后侧的孔口可见，两孔在筒内相交的线画虚线。',[
                    [self.axis('side_pin_axis',w(-18,17),w(23,17))],self.lines('side','pin'),self.lines('side','pin','dashed'),self.lines('top','pin','dashed'),
                    self.lines('front','plate rib','dashed')])
        assert not self.undrawn,self.undrawn
        self.camera=dict(yaw=-.75,pitch=.52)
        self.beat('finish','主、俯的左右端对正，主、左的底边齐平。俯视的前边对应左视的右边。',anchor=['body'])
        self.last()['focus']=[]
        self.groups[0]['id']=self.key


def build(course):
    scenes={}
    for part in (2,3):
        item=DrawingLesson(part)
        item.teach()
        g=item.groups[0]
        groups=course['concept']['groups']
        groups[:]=[old for old in groups if old['id']!=g['id']]
        opening=g['beats'][0]
        task=dict(id=item.key,title=TITLES[part],statement=opening['text'],source_questions=[],
                  source_image=item.s.data['entities']['reference']['image'],
                  lesson=dict(id=item.key,initial=opening['setup'],groups=[g],
                              characters_per_second=16,busy_policy='finish'))
        for index,old in enumerate(course['tasks']):
            if old['id']==item.key:
                course['tasks'][index]=task
                break
        else:
            course['tasks'].append(task)
        file=f'assets/course_scenes/{item.sid}.json'
        course['scenes'][item.sid]=file
        scenes[item.sid]=item.s.data
        write_json(APP/file,item.s.data)
    course['beginner_review']['beats']=[b['id'] for g in course['concept']['groups'] for b in g['beats']]
    return scenes


if __name__=='__main__':
    chapter=json.loads(CHAPTER.read_text(encoding='utf8'))
    build(chapter)
    write_json(CHAPTER,chapter)
    from build_navigation import build as publish
    publish()
