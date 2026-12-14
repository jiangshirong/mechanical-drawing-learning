"""Projection exercises from the workbook. Unmarked lengths use diagram units."""
from workbook_lesson import *

C='combination'
CUT='intersection_plane'
hull=Manifold.hull_points


def classify(part):
    if part==1:
        b=hull([(x,y,z) for r,d,z in [(25,20,0),(15,8,30)] for x in (-r,r) for y in (0,d)])
        b-=block(-7,7,-1,21,18,31)
        e=Views('2-7（1）','判断四条直线的位置','line',29,b)
        e.ask('在三视图中标出 AB、DE、AC、AD，判断各是什么线。')
        a,c,d=(-15,8,30),(-15,0,30),(-7,8,30)
        data=[('AB',[a,(-25,20,0)],'三个坐标都变，三面投影都倾斜。AB 是一般位置线。'),
              ('DE',[d,(-7,12.8,18)],'主、俯视中都竖直，左视中倾斜。DE 是侧平线。'),
              ('AC',[a,c],'主视中 A、C 重合。AC 垂直正面，是正垂线。'),
              ('AD',[a,d],'左视中 A、D 重合。AD 垂直侧面，是侧垂线。')]
    else:
        b=block(0,50,0,30,0,10)+poly([(0,0),(50,0),(50,15),(10,15),(0,10)],20,10)
        b+=prism_xz([(22,10),(50,10),(50,23),(40,23)],15,30)
        e=Views('2-7（2）','判断四个面的位置','plane',30,b)
        e.ask('在三视图中标出 A、B、C、D 面，判断各是什么面。')
        data=[('A',[(0,10,10),(10,15,10),(22,15,10),(22,30,10),(0,30,10)],'主、左视都积聚成水平线。A 是水平面。'),
              ('B',[(0,10,10),(10,15,10),(10,15,30),(0,10,30)],'俯视积聚成斜线。B 垂直水平面，是铅垂面。'),
              ('C',[(0,0,0),(0,30,0),(0,30,10),(0,10,10),(0,10,30),(0,0,30)],'左视显示 L 形实形。C 是侧平面。'),
              ('D',[(22,15,10),(40,15,23),(40,30,23),(22,30,10)],'主视积聚成斜线。D 垂直正面，是正垂面。')]
    e.known(F,T,S)
    for name,pts,_ in data:
        p=pts[-1] if part==1 else [sum(q[i] for q in pts)/len(pts) for i in range(3)]
        if name=='C':p=(0,6,8)
        if name=='DE':p=(-7,12.8,18)
        def tag(letter,p):
            e.s.entity(e.k(),world_labels=[dict(text=letter,at=[p[0],-p[1],p[2]],overlay=True,size=17)],color='ffda83')
        if name=='AB':tag('A',a)
        if name=='DE':tag('D',d)
        if name!='AD':tag(name[-1],p)
    e.group('mark','对应三面投影')
    old=[]
    for name,pts,tip in data:
        if part==2:pts=pts+[pts[0]]
        key=e.s.entity(e.k(),world=[[[x,-y,z] for x,y,z in pts]],role='attention',color='ffbe43',visible=False)
        stages=[[key]]
        for v in VIEWS:
            coords=[{F:e.f(x,z),T:e.t(x,y),S:e.w(y,z)}[v] for x,y,z in pts]
            if len(set(map(tuple,coords)))==1:mark=e.dots(e.k(),coords[0])
            else:mark=e.line(coords,color=AUX,width=3.5)
            mid=[sum(p[i] for p in coords)/len(coords) for i in range(2)]
            stages.append([mark,e.label(name,[mid[0]+2,mid[1]-3],size=15)])
        e.step(tip,*stages,hide=old)
        old=sum(stages,[])
    return e


def cut(n):
    if n==32:
        b=hull([(x,y,z) for a,z in [(20,0),(9,40)] for x,y in [(a,0),(-a,0),(0,a),(0,-a)]])
        b-=block(-5,5,-21,21,20,41)
        e=Views('2-32','开槽四棱台 · 补左视图',CUT,35,b)
        e.ask('求立体的侧面投影。')
        e.axis(F,(0,3),(0,-43));e.axis(T,(-23,0),(23,0));e.axis(T,(0,-23),(0,23))
        e.missing(S,'转底面前后顶点、槽口和槽底折点。主视凹口的底边给出槽底高度。',
                  [(0,-20),(0,20),(5,-4),(5,4),(0,-14.5),(0,14.5)],[(20,0),(5,20),(9,40)],
                  '两侧槽壁在左视重合。槽底中段被近侧挡住，画虚线。',
                  more=([(5,-9.5),(5,9.5)],[(5,20)]))
    if n==33:
        b=hull([(x,y,z) for a,d,z in [(30,20,0),(15,10,40)] for x in (-a,a) for y in (-d,d)])
        b-=block(-8,8,-21,21,24,41)
        e=Views('2-33','开槽四棱台 · 补俯视图',CUT,37,b)
        e.ask('补全截切后的水平投影。')
        e.known(F,S)
        e.axis(F,(0,3),(0,-43));e.axis(S,(0,3),(0,-43))
        for x in [-1,1]:
            e.draw(T,[(8*x,-10),(15*x,-10),(15*x,10),(8*x,10)],given=True)
            for y in [-1,1]:e.draw(T,[(15*x,10*y),(30*x,20*y)],given=True)
        e.draw(T,rect(-30,-20,60,40),given=True)
        e.axis(T,(0,-23),(0,23));e.axis(T,(-33,0),(33,0))
        e.group('slot','定位槽口')
        e.turnline()
        e.construct(T,'左视虚线两端给出槽底前后位置。与主视两条槽壁的下引线相交，定四角。',
                    [(-14,24),(14,24)],[(-8,24),(8,24)],
                    [e.draw(T,rect(-8,-14,16,28))],True)
        e.step('槽壁伸到斜面。把槽底四角分别连到顶面缺口。',
               [e.draw(T,[(x,10*s),(x,14*s)]) for x in (-8,8) for s in (-1,1)])
    if n in (34,36):
        r,a,h,z=20,8,47,30
        b=cylinder(r,h)
        if n==34:
            b-=block(-21,-a,-21,21,z,h+1)+block(a,21,-21,21,z,h+1)
        else:b-=block(-a,a,-21,21,z,h+1)
        e=Views(f'2-{n}',('圆柱削肩' if n==34 else '圆柱开槽')+' · 补左视图',CUT,38 if n==34 else 42,b)
        e.ask('根据两视图，补画左视图。')
        e.axis(F,(0,3),(0,-50));e.axis(T,(-23,0),(23,0));e.axis(T,(0,-23),(0,23))
        d=sqrt(r*r-a*a)
        e.paths[T].pop(('plate','dashed'),None)
        e.missing(S,'俯视圆定全宽，主视定总高。凸台保留前后最宽处，削肩两端由弦端转出。' if n==34 else
                  '俯视圆定下部全宽，槽口切去前后极点。转移弦端，定上部收窄的位置。',
                  [(0,-20),(0,20),(-8,-d),(-8,d)],[(20,0),(8,h),(8,z)],
                  '槽底中段被近侧圆柱面挡住，画虚线。两端露出的短边画实线。',
                  [e.axis(S,(0,-50),(0,3),False)],([(-8,-d),(-8,d)],[(8,z)]))
    return e


def ears(i):
    if i==1:
        b=block(-22,22,0,34,0,10)+arch(15,27,0,14)+block(-15,15,14,34,0,27)
        b-=cylinder(8.5,36,'y',(0,35,27))
        h,r,d=27,8.5,34
    elif i==2:
        b=block(-15,15,0,34,0,14)+arch(15,27,10,24)
        b-=block(-10,10,-1,35,-1,5)+cylinder(8.5,36,'y',(0,35,27))
        h,r,d=27,8.5,34
    else:
        b=arch(20,30,0,34 if i==3 else 26)
        if i==3:b-=arch(12,30,26,35)
        else:b+=arch(12,30,26,34)
        b-=cylinder(6.5,36,'y',(0,35,30))
        h,r,d=30,6.5,34
    e=Views(f'4-5（{i}）',['半圆槽耳座','底部开槽耳座','内凹拱座','外凸拱座'][i-1],C,46,b)
    e.ask('补画三视图中缺少的图线。')
    e.axis(F,(0,-e.h-3),(0,3));e.axis(F,(e.x-3,-h),(e.X+3,-h))
    e.axis(S,(-3,-h),(d+3,-h));e.axis(T,(0,-3),(0,d+3))
    def split(v,style,missing):
        e.lines(v,style,True,lambda p,q:not missing(p,q))
        return e.lines(v,style,False,missing)
    def horizontal(p,q):return abs(p[1]-q[1])<.001
    def vertical(p,q):return abs(p[0]-q[0])<.001
    def middle(p,q):return horizontal(p,q) and .01< -p[1]<e.h-.01
    if i==1:
        front=split(F,'solid',lambda p,q:horizontal(p,q) and abs(p[1]+h)<.01)
        top=split(T,'solid',lambda p,q:abs(p[1]-14)<.01 and abs(q[1]-14)<.01 or vertical(p,q) and abs(abs(p[0])-r)<.01)
        hidden=e.lines(T,'dashed')
        side=split(S,'solid',lambda p,q:horizontal(p,q) and abs(p[1]+10)<.01)
        e.lines(S,'dashed',True)
        e.step('耳板前方只到孔心高。半圆槽分开台面，主视图两侧各补一段横线。',front)
        e.group('foot','台阶和孔')
        e.turnline()
        e.construct(T,'左视台阶转到俯视，定耳板前缘。槽口可见，孔在耳板内的部分画虚线。',[(14,42)],[(-8.5,27),(8.5,27)],top+hidden,True)
        e.step('主视底板顶边向右引，左视补一条贯通的实线。',side)
    elif i==2:
        front=split(F,'solid',lambda p,q:middle(p,q) and abs(p[1]+14)<.01)
        side=split(S,'solid',lambda p,q:horizontal(p,q) and abs(p[1]+14)<.01 and min(p[0],q[0])>=9.99 and max(p[0],q[0])<=24.01)
        hidden=split(S,'dashed',lambda p,q:abs(p[1]+5)<.01)
        top=split(T,'solid',lambda p,q:horizontal(p,q) and .1<p[1]<33.9)
        holes=e.lines(T,'dashed')
        e.step('耳板前后都留有底板。主视补底板顶边，左视同一平面内不加线。',front,side)
        e.group('foot','底板和孔')
        e.turnline()
        e.construct(T,'左视耳板两侧向下引，转到俯视，补两条横边。',[(10,42),(24,42)],[],top,True)
        e.step('底槽从下方开入，横孔贯穿耳板。俯视画两组虚线，左视补槽底虚线。',holes,hidden)
    else:
        e.known(F,T)
        if i==4:
            e.paths[S]['plate','solid']=[[(0,0),(34,0),(34,-42),(26,-42),(26,-50),(0,-50),(0,0)],[(26,-42),(26,0)]]
        step=split(S,'solid',lambda p,q:vertical(p,q) and abs(p[0]-26)<.01 and min(p[1],q[1])>=-42.01)
        hidden=e.lines(S,'dashed')
        e.group('left','判断遮挡')
        e.turnline()
        e.construct(S,'俯视前端虚线围出凹槽。左视近侧仍是完整外壁。' if i==3 else '俯视前端凸出。转移台阶的位置，补出凸台与座身的交界。',[(12,26)],[(12,30)],step)
        e.construct(S,'孔上下缘向右引。孔在凹槽处终止，槽顶和槽底边被挡住。' if i==3 else
                    '孔穿过座身和凸台。主视孔的上下缘向右引，两条虚线贯通。',[(12,26)],[(0,h-r),(0,h+r)],hidden,True)
    return e


def flange(i):
    a,r,b,u,t,H=[(33,18,22,10,9,34),(32,20,20,9,9,34),(27,16,16,16,11,40),(31,20,15,0,11,40)][i-1]
    if i<=3:
        base=CrossSection.hull_points(circle(b)+circle(u,(a,0))+circle(u,(-a,0))).extrude(t)
    else:base=cylinder(42,t)^block(-44,44,-15,15,0,t)
    f=base+cylinder(r,H)
    if i<=2:
        for x in (-a,a):f+=cylinder(10 if i==1 else 7,14,centre=(x,0,0))
    for x in (-a,0,a):
        rad=([5.5,4,6,5.5] if x else [9.5,12,8.5,9.5])[i-1]
        f-=cylinder(rad,H+2,centre=(x,0,-1))
    e=Views(f'4-6（{i}）',['外伸底板','相切底板','长圆底板','相交底板'][i-1],C,47,f)
    e.ask('对照俯视图，补全主视图中缺少的图线。')
    # Use exact projected tangencies instead of the tessellated hull seams.
    if i<4:
        loop=CrossSection.hull_points(circle(b)+circle(u,(a,0))+circle(u,(-a,0))).to_polygons()[0].tolist()
        e.draw(T,loop+[loop[0]],given=True)
    else:
        ang=atan2(15,sqrt(42**2-15**2))
        beta=atan2(15,sqrt(20**2-15**2))
        for angle in (0,pi):
            e.draw(T,circle(20,start=angle+beta,end=angle+pi-beta),given=True)
            a0=angle-ang
            e.draw(T,[(20*cos(angle-beta),20*sin(angle-beta))]+circle(42,start=a0,end=angle+ang)+[(20*cos(angle+beta),20*sin(angle+beta))],given=True)
    for x in [-a,0,a]:
        rad=([5.5,4,6,5.5] if x else [9.5,12,8.5,9.5])[i-1]
        e.draw(T,circle(rad,(x,0)),given=True)
        if not x or i<3:e.draw(T,circle(r if not x else (10 if i==1 else 7),(x,0)),given=True)
    e.lines(F,'dashed',True)
    e.box=[e.x-7,-H-7,e.X-e.x+14,H+e.oy+e.Y+14]
    for x in (-a,0,a):
        e.axis(F,(x,2),(x,-H-3 if x==0 else -17))
        e.axis(T,(x,-e.Y-3 if x==0 else -10),(x,e.Y+3 if x==0 else 10))
    e.axis(T,(e.x-3,0),(e.X+3,0))
    extent=e.X
    e.draw(F,[(-r,-t),(-r,-H),(r,-H),(r,-t)],given=True)
    e.draw(F,[(-extent,-t),(-extent,0),(extent,0),(extent,-t)],given=True)
    line=[]
    for sign in (-1,1):
        if i<3:
            pad=10 if i==1 else 7
            left,right=sign*(a-pad),sign*(a+pad)
            e.draw(F,[(sign*r,-t),(left,-t),(left,-14),(right,-14),(right,-t)],given=True)
            if i==2:e.draw(F,[(right,-t),(sign*extent,-t)],given=True)
            edge=sign*(a+(b-u)*u/a) if i==1 else right
            line.append(e.draw(F,[(left,-t),(edge,-t)]))
        else:e.draw(F,[(sign*r,-t),(sign*extent,-t)],given=True)
        x=[0,r*(b-u)/a,0,sqrt(r*r-225)][i-1]
        line.append(e.draw(F,[(sign*r,-t),(sign*x,-t)]))
        if i==4:
            for a0 in (x,sqrt(42*42-225)):line.append(e.draw(F,[(sign*a0,-t),(sign*a0,0)]))
    text=['底板比中间圆台宽，前缘一直可见。两端凸台前方也有底板伸出。',
          '圆台与底板的两条斜边相切。找出靠前的两个切点，切点之间没有横棱。',
          '圆台只在正中一点与底板前边相切，底板顶边在主视中连成一线。',
          '圆台伸出底板。前边与圆相交，两交点之间看不到底板顶边。'][i-1]
    e.step(text)
    x=[r,r*(b-u)/a,r,sqrt(r*r-15*15)][i-1]
    y=[r,sqrt(r*r-x*x),r,15][i-1]
    guides=[e.guide_line(e.t(s*x,y if i!=1 else 0),e.f(s*x,0)) for s in [-1,1]]
    e.step(['从圆台两侧向上对正，沿底板顶面补横线。','把切点向上投到主视图，补左右两段横线。',
            '圆台两侧对正到主视图，在底板顶面高度补齐横线。',
            '交点向上投，左右各补一段横线和一条竖向交线。'][i-1],guides,line,clear=guides)
    return e


def wedges(i):
    if i==1:
        b=prism_xz([(0,0),(50,0),(50,29),(40,26),(34,10),(19,10),(15,20),(0,16)],0,36)
        b=b^poly([(0,0),(50,0),(50,36),(0,18)],32)
    if i==2:
        b=prism_xz([(0,0),(50,0),(50,28),(29,28),(0,8)],0,32)
        b=b^poly([(0,0),(50,0),(50,32),(16,32),(0,16)],32)
        b-=block(-1,51,10,22,20,32)
    if i==3:
        b=block(0,50,0,32,0,10)+poly([(0,0),(50,0),(50,26),(0,6)],20,10)
        b-=block(15,35,-1,33,19,31)
    if i==4:
        b=hull([(x,y,z) for x in (0,50) for y in (0,30) for z in (0,28) if (x,y,z)!=(0,30,28)]+[(30,30,28)])
        b-=block(-1,51,6,24,-1,15)
    e=Views(f'4-7（{i}）',['斜边槽块','斜坡开槽','斜壁台阶','切角通槽'][i-1],C,48,b)
    e.ask('根据立体图，完成三视图。')
    if i==1:e.paths[T].pop(('plate','dashed'),None)
    if i==1:
        e.missing(S,'俯视斜边上每个折点转出深度，主视同名折点向右取高。按顺序连接。',[(0,18),(15,23.4),(19,24.84),(34,30.24),(40,32.4),(50,36)],[(0,16),(15,20),(19,10),(40,26),(50,29)],
                  '低处槽底被左侧凸起遮住，按折点高度补虚线。')
    if i==2:
        e.paths[F]['plate','dashed']=[[(17.4,-20),(50,-20)]]
        e.known(F)
        e.draw(S,[(0,-28),(10,-28),(10,-20),(22,-20),(22,-28),(32,-28),(32,0),(0,0),(0,-28)],given=True)
        x=29*12/20
        e.draw(T,[(0,0),(50,0),(50,32),(16,32),(0,16),(0,0)],given=True)
        for d in [10,22]:e.draw(T,[(50,d),(34,d)],given=True)
        e.group('slot','定位坡面与槽底')
        e.construct(T,'主视斜边与槽底虚线相交。向下对正，延长两条槽边到这里，再连槽底前缘。',[],
                    [(x,20)],[e.draw(T,[(34,10),(x,10),(x,22),(34,22)])])
        e.construct(T,'从坡顶折点向下引。槽内没有顶面，这条线在槽口断开。',[],[(29,28)],
                    [e.draw(T,[(29,u),(29,v)]) for u,v in [(0,10),(22,32)]])
        e.group('side','补左视图下部折线')
        e.turnline()
        e.construct(S,'俯视左端的折角转到左视，主视取两个端点的高度。连横边、竖边和短斜边。',[(0,16),(16,32)],[(0,8),(16,16*20/29+8)],
                    [e.draw(S,[(0,-8),(16,-8),(32,-8-16*20/29)]),e.draw(S,[(16,-8),(16,0)])],True)
    if i==3:
        e.missing(S,'斜壁前缘转出深度。主视图的底板、槽底和两肩分别给三档高度。',[(0,6),(15,12),(35,20),(50,26),(50,32)],[(0,10),(15,19),(35,30)],
                  '左肩挡住槽底靠后的一段，遮住的部分画虚线。')
    if i==4:
        e.paths[F]['plate','solid']=[rect(0,-28,50,28),[(0,0),(30,-28)]]
        e.group('notch','切面与槽口')
        e.construct(F,'左视斜线被槽口截断。把两端向左引，在主视中补出斜切面上的槽口折边。',[],[(24,5.6),(14,15)],
                    [e.draw(F,[(0,-5.6),(30*15/28-6,-15),(0,-15)])])
        e.missing(T,'转出前后边和槽口折点。主视斜边上端向下引，连切角边和露出的槽口边。',[(0,28),(30,0),(24,5.6),(30-30*15/28,15)],[(30,28),(0,0),(50,28),(30*15/28-6,15)],
                  '底槽被顶面挡住。由左视槽口两边转深度，画两条虚线。',more=([(6,15),(24,15)],[(0,0)]))
    return e


def mount(i):
    if i==1:
        back=block(-24,24,0,11,0,35)+block(-18,18,0,11,35,41)
        for x in [-18,18]:back+=cylinder(6,11,'y',(x,11,35))
        front=block(-24,24,11,31,0,19)-cylinder(19,22,'y',(0,32,30))
        b=back+front-block(-13,13,18,32,-1,20)-cylinder(6,13,'y',(0,12,30))
    elif i==2:
        b=CrossSection.hull_points(circle(16,(46,0))+[(0,-8),(0,8)]).extrude(26)
        b-=block(31,65,-18,18,16,28)+block(-1,23,-18,18,8,18)
        b-=cylinder(6.5,30,centre=(46,0,-1))
    elif i==3:
        # Each cheek is bounded by a plane rising with x and a plane falling
        # with depth. Their common edge projects to the diagonal in plan.
        cross=[(-25,0),(25,0),(25,30),(18,30),(6,11),(6,6),(-6,6),(-6,11),(-18,30),(-25,30)]
        b=prism_xz(cross,0,30)
        b=b^hull([(x,y,z) for x in (-26,26) for y,z in [(0,0),(30,0),(30,11),(10,30),(0,30)]])
        notch=6+12*9/19
        b-=block(-notch,notch,-1,6,-1,31)
    else:
        b=block(-34,34,-24,4,6,26)
        for x in [-34,28]:b+=block(x,x+6,-24,4,0,6)
        b+=cylinder(24,12,centre=(0,0,6))+cylinder(15,8,centre=(0,0,18))
        b-=cylinder(7,30,centre=(0,0,0))+cylinder(11,4,centre=(0,0,23))
    e=Views(f'4-8（{i}）',['圆弧槽支架','叉形连杆','斜面筋座','阶梯孔座'][i-1],C,49,b)
    e.ask('根据两视图，补画第三视图。')
    if i==3:
        # Keep the printed side elevation, without adding an extra shoulder line to the givens.
        e.paths[S]['plate','dashed']=[[(0,-20),(6,-20),(6,0)],[(6,-6),(30,-6)]]
        e.paths[F]['plate','dashed']=[[(a,0),(a,-20)] for a in (-notch,notch)]
    if i==1:
        e.axis(F,(0,-44),(0,0));e.axis(F,(-10,-30),(10,-30));e.axis(T,(0,-2),(0,33))
        e.missing(S,'转移后板前缘和底座前端。主视给出板高、圆角起点和底座顶高。',[(24,11),(24,31)],[(18,41),(24,35),(24,19)],
                  '横孔被后板挡住，前方的凹槽被近侧支脚挡住。两处都用虚线。',more=([(13,18)],[(0,36),(0,24),(0,11)]))
    elif i==2:
        e.axis(T,(0,0),(65,0));e.axis(T,(46,-19),(46,19));e.axis(F,(46,3),(46,-20))
        e.missing(S,'从叉口两端、台阶和圆头取三组宽度，用主视的叉口上下边和台阶定高。',
                  [(0,8),(0,-8),(46,16),(46,-16)],[(0,8),(0,18),(31,26),(31,16)],
                  '圆头通孔从左侧看被挡住。转移孔的前后极点，画两条竖虚线。',more=([(46,-6.5),(46,6.5)],[(46,16)]))
    elif i==3:
        e.missing(F,'俯视各条纵边向上引，左视折点向左取高。两边的斜面在主视中对称。',[(25,10),(18,10),(6,30),(-6,30),(-18,10),(-25,10)],[(0,30),(30,11),(6,6),(0,20)],
                  '后缺口的两条边被斜面挡住。俯视取缺口宽度，左视取高度，补两条竖虚线。')
    else:
        e.axis(F,(0,-29),(0,1));e.axis(T,(0,-27),(0,27));e.axis(T,(-27,0),(27,0))
        e.missing(S,'转移底座前后边与两段圆弧顶点。用主视台阶取高，上小下大。',[(34,-24),(34,4),(0,15),(0,24)],[(34,0),(28,6),(15,18),(15,26)],
                  '孔口大、下段小。两圆各取前后极点，转到左视画阶梯虚线。',[e.axis(S,(0,-29),(0,2),False)], ([(0,d) for d in [-11,-7,7,11]],[(11,23)]))
    return e


def bracket(i):
    if i==1:
        plate=block(0,70,0,31,0,10)-oval(20,40,8,-1,12).translate((0,19,0))
        wall=CrossSection.hull_points(circle(12,(36,30))+[(24,10),(70,10)]).extrude(8).rotate((90,0,0)).translate((0,8,0))
        b=plate+wall-cylinder(8,10,'y',(36,9,30))
    if i==2:
        plate=CrossSection.hull_points(circle(23)+[(s*35,t*9) for s in [-1,1] for t in [-1,1]]).extrude(10)
        for s in (-1,1):
            plate-=cylinder(5,12,centre=(30*s,0,-1))+block(30*s-5 if s<0 else 30,35*s+5 if s>0 else -30,-5,5,-1,11)
        b=plate+cylinder(16,33)-cylinder(10,25,centre=(0,0,13))-cylinder(6,18,centre=(0,0,-1))
        b-=cylinder(6,20,'y',(0,20,23))
    if i==3:
        plate=poly([(-25,0),(25,0),(25,20),(20,27),(-20,27),(-25,20)],10)
        b=plate+block(-17,17,0,14,10,44)+arch(12,27,14,21).translate((0,0,0))
        b-=block(-9,9,-1,7,-1,46)+cylinder(6,30,'y',(0,24,27))
    if i==4:
        b=block(-36,36,-18,18,0,10)-block(-37,-26,-7,7,-1,12)-block(26,37,-7,7,-1,12)
        b+=block(-15,15,-18,18,10,14)+arch(15,25,-18,-10)+arch(15,25,10,18)
        b-=cylinder(6,16,centre=(0,0,-1))+cylinder(7.5,40,'y',(0,20,25))
    e=Views(f'4-9（{i}）',['长槽斜撑座','带孔圆台座','前凸耳支座','双耳叉座'][i-1],C,50 if i<3 else 51,b)
    e.ask('根据主、俯视图，补画左视图。')
    x,h,r=[(36,30,8),(0,23,6),(0,27,6),(0,25,7.5)][i-1]
    e.axis(F,(x,-h-r-5),(x,-h+r+5));e.axis(F,(x-r-5,-h),(x+r+5,-h))
    d=e.y;D=e.Y
    if i==1:
        e.axis(T,(8,19),(52,19))
        for a in (20,40):e.axis(T,(a,8),(a,30))
        e.draw(S,[(0,-30),(0,0),(31,0)],given=True,style='thin')
    else:
        e.axis(T,(0,d-2),(0,D+2))
        if i!=3:e.axis(T,(e.x-3,0),(e.X+3,0))
    if i==4:
        e.axis(S,(0,-44),(0,3))
        e.draw(S,[(-23,0),(23,0)],style='thin',given=True)
    e.missing(S,['竖板在底座后边。把板厚转到左视，从主视圆弧最高处向右定高。',
                 '底板最宽处在中间。圆台外圆前后两端定台宽，两侧缺口转成中间的凹口边。',
                 '后面的高板、前面的小耳依次转出厚度。高板顶和耳顶分别取高。',
                 '底板上的两耳一前一后。转移四条耳边，耳顶等高，中间低台按虚线取高。'][i-1],
              [[(0,0),(24,8),(70,31)],[(0,-23),(0,23),(0,-16),(0,16),(35,5),(35,-5)],
               [(25,0),(17,14),(12,21),(20,27)],[(15,a) for a in [-18,-10,10,18]]][i-1],
              [[(0,10),(36,42)],[(35,10),(16,33)],[(25,10),(12,39),(17,44)],[(36,10),(15,14),(0,40)]][i-1],
              ['横孔只穿过后板。长圆槽取前后两条直边，在底板内画竖虚线。',
               '竖孔有台阶。俯视的横孔虚线只在前侧，横孔通到内腔就停止。',
               '后缺口在左视被侧壁挡住，横孔的虚线从缺口底延伸到前耳。',
               '横孔虚线只画在两耳内。底孔取俯视圆的前后极点，画到中间低台。'][i-1],
              [e.axis(S,(d-2,-h),(D+2,-h),False)],
              ([[(20,11),(20,27)],[(0,a) for a in [-10,-6,6,10]],[(9,7)],[(0,-6),(0,6)]][i-1],[(x,h-r),(x,h+r)]))
    return e


def exercises():
    for f,ns in [(classify,[1,2]),(cut,[32,33,34,36]),(ears,range(1,5)),(flange,range(1,5)),
                 (wedges,range(1,5)),(mount,range(1,5)),(bracket,range(1,5))]:
        for i in ns:yield f(i)
