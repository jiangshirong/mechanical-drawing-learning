"""Local views, keys, gear conventions and dimension reading."""
from workbook_lesson import *
from course_gears import involute_outline
from course_solids import hatches
from PIL import ImageFilter
import numpy as np


class Sheet(Lesson):
    def photo(self,n,box,at,w):
        im=Image.open(ARCHIVE/f'{n}.jpg').convert('L')
        # Crop by coordinates on a 1450 px wide proof, discard margins and notes.
        ratio=im.width/1450
        crop=im.crop(tuple(round(v*ratio) for v in box))
        bg=np.asarray(crop.filter(ImageFilter.GaussianBlur(19)),float)
        gray=np.asarray(crop,float)
        Image.fromarray(np.uint8(np.clip(255-2.15*np.maximum(0,bg-gray-6),0,255))).save(APP/self.source)
        self.s.entity('print',image=self.source,rect=[*at,w,w*crop.height/crop.width],ink=INK)

    def dim(self,p,q,offset,text,given=False):
        x,y=p;X,Y=q
        v=x==X
        a,b=(offset,y) if v else (x,offset)
        c,d=(offset,Y) if v else (X,offset)
        result=[self.line([p,(a,b),(c,d),q],'thin',given)]
        for u,w,s in [(a,b,1),(c,d,-1)]:
            result.append(self.line([(u-.65,w+1.8*s),(u,w),(u+.65,w+1.8*s)] if v else
                            [(u+1.8*s,w-.65),(u,w),(u+1.8*s,w+.65)],'thin',given))
        result.append(self.label(text,[(a+c)/2+(5 if v else 0),(b+d)/2-(0 if v else 3)],given))
        return result

    def hatch(self,ring,given=False):
        return self.s.entity(self.k(),paths={F:[path(p,'thin',width=1) for p in hatches([ring],2.4)]},visible=given,ink=INK)

    def cross(self,x,y,w,h,given=False):
        return [self.line([(x-w,y),(x+w,y)],'axis',given),self.line([(x,y-h),(x,y+h)],'axis',given)]

    def read(self,msg,*boxes):
        old=self.guides.copy()
        keys=[self.ink(self.k(),rect(*r),guide=True) for r in boxes]
        self.step(msg,keys,hide=old)


def directed(i):
    if i==1:
        base=CrossSection.hull_points(circle(17)+circle(25,(63,0))).extrude(8)
        b=base+cylinder(17,27)+cylinder(25,47,centre=(63,0,0))+block(-23,0,-10,10,0,25)
        b+=prism_xz([(13,8),(41,8),(41,32),(13,21)],-6,6)
        b-=cylinder(10,30)+cylinder(14,51,centre=(63,0,0))+cylinder(6,26,'x',(-24,0,15))
        pad=block(20,30,-11,11,18,34)
        for z in [18,34]:pad+=cylinder(11,10,'x',(20,0,z))
        b+=pad.rotate((0,0,-45)).translate((63,0,0))
        for z in [18,34]:b-=cylinder(6.5,24,'x',(9,0,z)).rotate((0,0,-45)).translate((63,0,0))
    else:
        b=arch(23,56,0,10)+block(-19,19,-20,0,0,10)+cylinder(19,10,centre=(0,-20,0))
        b-=cylinder(13,14,'y',(0,12,56))+cylinder(12,14,centre=(0,-20,-1))
        arm=block(-6,26,0,10,0,32)+cylinder(16,10,'y',(26,10,16))
        arm-=oval(17,24,7.5,0,12).rotate((90,0,0)).translate((0,11,16))
        b+=arm.rotate((0,0,30)).translate((28,0,0))+block(21,29,0,10,0,32)
    e=Sheet(f'5-2（{i}）','局部视图与斜视图' if i==1 else '斜臂的局部视图','combination',53,b)
    e.photo(53,(253,147,595,475) if i==1 else (733,140,1010,522),(0,0),100)
    e.box=[-3,-3,162,144 if i==2 else 105]
    if i==1:
        e.ask('画出 B 向局部视图和 A 向斜视图。')
        e.camera=dict(yaw=-pi/2,pitch=0.)
        e.group('B','正对左端')
        e.step('沿 B 向右看。俯视取方头宽度，主视取高度，只画端面。',
               [e.label('B',[128,5]),e.line(rect(118,10,20,25))])
        e.step('两条虚线之间是孔径。孔心取主视轴线高度，正对孔口画圆。',e.cross(128,20,13,10),[e.line(circle(6,(128,20)))])
        e.camera=dict(yaw=pi/4,pitch=0.)
        e.group('A','正对斜台')
        e.step('沿 A 看斜台。宽度量俯视图中垂直箭头的端边，高度取自主视图。',[e.label('A',[128,49])],e.cross(128,73,15,22))
        edge=circle(11,(128,65),start=pi,end=2*pi)+circle(11,(128,81),start=0,end=pi)+[[117,65]]
        e.step('两孔上下排列。以两孔心为圆心画外半圆，接两条公切线。',
               [e.line([(114,y),(142,y)],'axis') for y in [65,81]],[e.line(edge)])
        e.step('从俯视图的孔壁虚线量直径，画两个等大的圆孔。',[e.line(circle(6.5,(128,y))) for y in [65,81]])
    else:
        e.ask('画出 A 向局部视图。')
        e.camera=dict(yaw=pi/6,pitch=0.)
        e.group('A','展开斜臂端面')
        e.step('沿箭头看，斜臂显示实长。主视取高度，俯视沿斜臂量到圆头中心。',[e.label('A',[130,39])],e.cross(136,64,23,19))
        e.step('圆头半径等于臂高的一半。画半圆，向左接上下边。',[e.line([(110,48)]+circle(16,(136,64),start=-pi/2,end=pi/2)+[(110,80)])],
               [e.line([(110,48),(109,54),(111,63),(109,71),(110,80)],'thin')])
        slot=circle(7.5,(127,64),start=pi/2,end=3*pi/2)+circle(7.5,(134,64),start=-pi/2,end=pi/2)+[[127,71.5]]
        e.step('槽宽取自主视，两圆心的距离沿俯视斜边量。两端半圆用直线相切连接。',
               [e.line([(x,54),(x,74)],'axis') for x in [127,134]],[e.line(slot)])
    return e


def section_key(e,x,y,r,w,t,side=False):
    # A-A looks along +x: the keyway on the viewer's side appears on the right.
    angle=atan2(w/2,sqrt(r*r-w*w/4))
    a=0 if side else -pi/2
    arc=circle(r,(x,y),start=a+angle,end=a+2*pi-angle)
    slot=[arc[-1],(x+r-t,y-w/2),(x+r-t,y+w/2),arc[0]] if side else [
          arc[-1],(x-w/2,y-r+t),(x+w/2,y-r+t),arc[0]]
    e.step('沿 A 向右看，朝前的槽在断面右侧。按轴径画外圆，槽口留空。' if side else '轴径 20，查平键表得键宽 6、高 6，轴槽深 3.5。槽口向上。',[e.line(arc)])
    e.step('槽宽从中心线向两边各分一半，槽底从外圆极点向内量。只在材料上画剖面线。',[e.line(slot)],[e.hatch(arc+slot[1:])])
    if side:
        dims=e.dim((x+r-t,y-w/2),(x+r-t,y+w/2),x+r+6,'8')+e.dim((x-r,y),(x+r-t,y),y+r+6,'21')
    else:
        dims=e.dim((x-w/2,y-r+t),(x+w/2,y-r+t),y-r-6,'6')+e.dim((x,y-r+t),(x,y+r),x+r+5,'16.5')
    e.step('槽底到对面母线的距离为 25 − 4 = 21。' if side else '槽底到对面母线为 20 − 3.5 = 16.5。',dims)


def gear(n):
    shaft=n==10
    m,z,w=(2,30,30) if shaft else (3,20,24)
    d=m*z;ra=(d+2*m)/2;rf=(d-2.5*m)/2
    b=CrossSection([involute_outline(m,z)]).extrude(w).rotate((90,0,90))
    if shaft:
        b+=cylinder(15,20,'x',(30,0,0))+cylinder(12.5,38,'x',(50,0,0))
        b-=oval(60,80,4,8.5,8).rotate((90,0,0))
    else:b-=cylinder(16.5,26,'x',(-1,0,0))+block(-1,25,-4,4,0,20)
    e=Sheet(f'6-{n}','齿轮轴与键槽断面' if shaft else '直齿圆柱齿轮','gears',54 if not shaft else 55,b)
    e.s.data['parameters'].update(module=m,teeth=z,diameters=[ra*2,d,rf*2])
    e.ask('m＝2，z＝30。按 1∶1 补画轮齿并标三圆直径，画 A−A 断面并标键槽尺寸（宽 8，深 4）。' if shaft else
          'm＝3，z＝20。计算并标注三圆直径，补全轮齿部分。')
    e.box=[-46,-50,205 if shaft else 166,100]
    g=lambda p,style='solid':e.line(p,style,True)
    g([(-6,0),(91 if shaft else 30,0)],'axis')
    for x in [0,w]:g([(x,-rf),(x,rf)])
    if shaft:
        g([(30,-15),(50,-15),(50,15),(30,15)])
        g([(50,-12.5),(86,-12.5),(88,-10.5),(88,10.5),(86,12.5),(50,12.5)])
        g([(86,-12.5),(86,12.5)])
        g(circle(4,(60,0),start=pi/2,end=3*pi/2)+circle(4,(80,0),start=-pi/2,end=pi/2)+[[60,4]])
        e.dim((88,-12.5),(88,12.5),94,'Ø25',True)
        e.dim((50,15),(60,4),33,'10',True);e.dim((60,4),(80,4),33,'20',True)
        for s in [-1,1]:
            g([(74,16*s),(74,23*s),(79,23*s),(77,22*s),(79,23*s),(77,24*s)])
            e.label('A',(69,23*s),True)
        e.cross(130,0,16,16,True);e.label('A−A',(130,-22),True)
    else:
        for a in (-20,-16.5,16.5):g([(0,a),(w,a)])
        for y,Y in [(-rf,-20),(16.5,rf)]:e.hatch(rect(0,y,w,Y-y)[:-1],True)
        e.cross(72,0,37,37,True)
        angle=atan2(4,sqrt(16.5**2-16))
        arc=circle(16.5,(72,0),start=-pi/2+angle,end=3*pi/2-angle)
        g(arc+[(68,-20),(76,-20),arc[0]])
    e.group('teeth','计算与画三圆')
    for r,name,expr,style,offset in [(30,'分度圆',f'{m} × {z}','axis',-24),(ra,'齿顶圆',f'60 ＋ 2 × {m}','solid',-38),(rf,'齿根圆',f'60 − 2.5 × {m}','thin' if shaft else 'solid',-10)]:
        lines=[e.line([(-2 if style=='axis' else 0,y),(w+2 if style=='axis' else w,y)],style) for y in (-r,r)]
        if r==ra:lines+=[e.line([(x,s*rf),(x,s*ra)]) for s in [-1,1] for x in [0,w]]
        if not shaft:lines.append(e.line(circle(r,(72,0)),'thin' if r==rf else style))
        label=e.dim((0,-r),(0,r),offset,f'Ø{2*r:g}')
        e.step(f'{name}直径为 {expr} = {r*2:g} mm。'+('剖视中的齿根线用粗实线，端面齿根圆用细实线。' if not shaft and r==rf else
               '用细点画线。' if style=='axis' else '用细实线。' if style=='thin' else '用粗实线。'),lines,label)
    if shaft:
        e.group('key','画 A−A 移出断面')
        section_key(e,130,0,12.5,8,4,True)
    for g in e.groups[1:]:
        for beat in g['beats']:beat['display_layout']='paper'
    return e


def keyseat():
    b=cylinder(10,43,'x',(-16,0,0))+cylinder(15,5,'x',(-5,0,0))+cylinder(8,10,'x',(27,0,0))
    b-=oval(6,20,3,6.5,6)
    e=Sheet('6-9','A 型普通平键槽','removed_section',54,b)
    e.ask('轴径 20，A 型普通平键长 20。查表确定键槽尺寸，补全主视和断面并标注。')
    e.box=[-25,-65,82,93]
    e.line([(-22,0),(42,0)],'axis',True);e.cross(13,-40,13,13,True)
    e.line([(-16,-10),(-5,-10),(-5,-15),(0,-15),(0,-10),(3,-10)],given=True)
    e.line([(23,-10),(27,-10),(27,-8),(37,-8),(37,8),(27,8),(27,10),(0,10),(0,15),(-5,15),(-5,10),(-16,10),(-16,-10)],given=True)
    for x,h in [(-5,10),(0,10),(27,8)]:e.line([(x,-h),(x,h)],given=True)
    e.line([(3,-10),(5,-4),(12,-3),(21,-4),(23,-10)],'thin',True)
    e.group('section','查表和画断面')
    section_key(e,13,-40,10,6,3.5)
    e.group('front','补主视图')
    e.step('A 型键两端为圆头。主视的局部剖视中，槽长 20，槽底距轴线 6.5。',
           [e.line([(3,-10),(3,-6.5),(23,-6.5),(23,-10)])],
           [e.hatch([(3,-10),(5,-4),(12,-3),(21,-4),(23,-10),(23,-6.5),(3,-6.5)])])
    e.step('标槽长和轴径。',e.dim((3,-10),(23,-10),-18,'20'),e.dim((27,-10),(27,10),43,'Ø20'))
    return e


def fits(i):
    e=Sheet(f'7-1（{i}）','读配合代号' if i==1 else '标出孔轴极限偏差','requirements',56)
    e.photo(56,(587,118,929,320) if i==1 else (302,389,975,614),(0,0),140)
    e.box=[-5,-4,150,93] if i==1 else [-11,-16,164,80]
    e.s.data['parameters']['table']='ISO 286, >30 to 50 mm, deviations in μm'
    if i==1:
        e.ask('解释 Ø42 H7/n6 中的 42、n、6 和 7，判断基准制和配合种类。')
        e.read('Ø42 是孔和轴共同的基本尺寸，单位为毫米。',(11,25,13,27))
        e.read('上面是孔 H7，下面是轴 n6。小写 n 是轴的基本偏差代号。',(12,26,10,13))
        e.read('H 孔的下偏差为零，采用基孔制。7 是孔的公差等级，6 是轴的公差等级。',(12,26,10,13))
        e.group('limits','第三问：基准制与配合种类')
        e.step('查 30 至 50 mm 尺寸段，孔为 42.000～42.025，轴为 42.017～42.033。',hide=e.guides)
        e.step('第三问的答案是基孔制的过渡配合。H 孔的下偏差为零，所以是基孔制。最大间隙为 0.008 mm，最大过盈为 0.033 mm，所以是过渡配合。')
    else:
        e.ask('按 Ø42 H7/n6、Ø32 H7/k6，在零件图上标基本尺寸和极限偏差。')
        e.step('外座与套外圆配 Ø42，套内孔与轴配 Ø32。两处孔都是 H7。')
        e.group('limits','查表标偏差')
        for text,x,y,Y,off,value in [
            ('Ø42 孔查 H7，上偏差 +25 μm，下偏差 0。换算成毫米标注。',6,15.7,34.7,-1,'Ø42  +0.025 / 0'),
            ('套外圆查 n6，上、下偏差分别为 +33、+17 μm。',63,14.8,32.8,54,'Ø42  +0.033 / +0.017'),
            ('套内孔 Ø32 也在大于 30 至 50 这一档，仍取 H7。',82,18.2,28.7,88,'Ø32  +0.025 / 0'),
            ('轴查 k6，上、下偏差为 +18、+2 μm。',108,18,28.3,99,'Ø32  +0.018 / +0.002')]:
            top=off in (54,99)
            y0=-7 if top else 53
            center=off+10 if off<10 else off+3
            lines=[e.line([(x,y),(off,y),(off,Y),(x,Y)],'thin',color=TEAL)]
            for v,u in [(y,1),(Y,-1)]:
                lines.append(e.line([(off-.6,v+1.7*u),(off,v),(off+.6,v+1.7*u)],'thin',color=TEAL))
            base,upper,_,lower=value.split()
            e.step(text,lines,[e.line([(off,y if top else Y),(off,y0)],'thin',color=TEAL)],
                   [e.label(base,(center-4,y0),size=16),e.label(upper,(center+4,y0-1.6),size=14),e.label(lower,(center+4,y0+1.6),size=14)])
    return e


def shaft_read():
    e=Sheet('7-3','读从动轴零件图','part_drawing',57)
    e.photo(57,(580,107,1070,626),(0,0),147)
    e.box=[-5,-5,157,165]
    e.ask('读从动轴零件图。① 用了几个图形？分别是什么图？')
    def prompt(n,text):
        e.beat('ask'+str(n),text,hide=list(e.guides),kind='problem')
        e.guides.clear()
        e.groups[-1]['beats'][-1]['setup']=dict(view_box=[-4,-3,155,132])
    e.read('① 共四个图形。上面一个主视图，下面两个移出断面图，左下是局部放大图。',(13,23,125,41),(39,77,88,37),(1,78,34,36))
    prompt(2,'② 几个轴段标了极限偏差？哪些与轴承、齿轮配合？各自的粗糙度是多少？')
    e.read('② 四个轴段标有极限偏差。两段 Ø30 配滚动轴承，表面均为 Ra 0.8。',(13,24,24,34),(76,24,13,34))
    e.read('Ø32 和 Ø24 两段有键槽，与齿轮配合。两处都是 Ra 1.6。',(37,23,28,34),(102,22,29,35))
    prompt(3,'③ 右端键槽的长、宽、深和定位尺寸各是多少？')
    e.read('③ 右槽长 25，距轴肩 3。A−A 给出宽 6，槽底距另一边 20，深度为 24 − 20 = 4 mm。',(94,55,36,14),(91,78,34,37))
    e.group('datum','基准与同轴度')
    prompt(4,'④ 指出轴向和径向的主要基准。')
    datum_arrows=[
        [(19,35),(19,41.6)],[(17.8,39.6),(19,41.6),(20.2,39.6)],
        [(55,34),(64.1,34)],[(62,32.8),(64.1,34),(62,35.2)],
        [(81,34),(73.9,34)],[(76,32.8),(73.9,34),(76,35.2)]]
    e.step('④ 径向以轴线为基准。轴向看 56 和 73 的尺寸界线，分别从 Ø36 轴环两端面起量。',
           *[[e.ink(e.k(),p,guide=True) for p in datum_arrows[i:i+2]] for i in (0,2,4)])
    prompt(5,'⑤ 以右端 Ø30 轴线为基准 A，标出左端 Ø30 轴线的同轴度公差 Ø0.02。')
    # Keep leaders aligned with the corresponding diameter dimension lines.
    before_frame=set(e.parts)
    a=e.line([(81.7,54),(81.7,62),(86,62)],'thin',color=TEAL)
    tri=e.line([(80.7,54),(82.7,54),(81.7,57),(80.7,54)],color=TEAL)
    e.step('⑤ 右侧 Ø30 轴线为基准 A。把基准符号与这段直径的尺寸线对齐。',[a,tri,e.line(rect(86,59,6,6),'thin',color=TEAL),e.label('A',(89,62),size=13)],hide=e.guides)
    frame=[e.line(rect(2,5,35,7),'thin',color=TEAL)]+[e.line([(x,5),(x,12)],'thin',color=TEAL) for x in [9,30]]
    marks=[e.line(circle(r,(5.5,8.5)),'thin',color=TEAL) for r in (1.1,2.1)]
    e.step('框格引向左侧 Ø30 的直径尺寸线。两同心圆表示同轴度，公差带直径为 0.02。',
           [e.line([(15.2,29.5),(15.2,12)],'thin',color=TEAL),e.line([(14.2,27.5),(15.2,29.5),(16.2,27.5)],'thin',color=TEAL)],
           frame,marks+[e.label('Ø0.02',(19.5,8.5),size=14),e.label('A',(33.5,8.5),size=13)])
    e.group('finish','粗糙度和直线度')
    e.guides.extend(k for k in e.parts if k not in before_frame)
    prompt(6,'⑥ 哪些表面的粗糙度要求最高？最高、最低要求对应的 Ra 值是多少？')
    e.read('⑥ Ra 越小，表面要求越高。两段 Ø30 外圆为 Ra 0.8，最低要求是 Ra 12.5。',(19,21,13,8),(74,21,14,9),(83,114,29,10))
    prompt(7,'⑦ 图中短横线与 0.006 组成的公差框格表示什么？')
    e.read('⑦ 框内短横线表示直线度。引线指向 Ø32 外圆母线，公差为 0.006 mm。',(61,8,29,10),(35,10,4,20))
    boxes=[[-4,-3,155,132],[-4,14,155,55],[-4,14,155,55],[69,19,83,104],
           [-4,0,155,83],[-4,0,155,83],[-4,0,155,83],[-4,0,155,130],[21,0,93,54]]
    for beat,box in zip([b for g in e.groups for b in g['beats'] if b['kind']!='problem'],boxes,strict=True):
        beat['setup']=dict(view_box=box)
    return e


def exercises():
    for i in [1,2]:yield directed(i)
    yield gear(8)
    yield keyseat()
    yield gear(10)
    for i in [1,2]:yield fits(i)
    yield shaft_read()
