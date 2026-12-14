"""Worked projection constructions for the four existing section-line examples."""
from math import pi, sqrt

from course_basic_teaching import anchor, trace_in_order
from course_geometry import Scene, circle, path, project


def screen(view, point):
    return anchor(view, point[0], view, point[1])


def guide(scene, name, *points, ink='b25d26'):
    scene.entity(name, sheet_paths=[path(list(points),'dashed')], ink=ink, visible=False)


def dot(scene, name, view, point, label):
    scene.entity(name, dots={view:[point]}, labels=[dict(view=view,at=point,text=label,size=16)],
                 ink='b25d26', visible=False)


def locate_side(scene, point, extent, base=0):
    """Map signed depth through the 45° line, then bring height from front."""
    x,y,z = point
    guide(scene,'walk_base',screen('front',[x,-base]),screen('left',[extent,-base]),ink='74838d')
    guide(scene,'walk_miter',anchor('left',-extent,'top',extent),anchor('left',extent,'top',-extent),ink='74838d')
    turn = anchor('left',-y,'top',y)
    guide(scene,'walk_depth',screen('top',[x,y]),turn,screen('left',[-y,-base]))
    scene.ink('walk_carrier','left',[[[-y,-base],[-y,-(z+8)]]],'dashed',ink='b25d26',visible=False)
    guide(scene,'walk_height',screen('front',[x,-z]),screen('left',[-y,-z]))
    dot(scene,'walk_left_point','left',[-y,-z],'a″')


def prism_finish(s):
    """Construct side edges from the same retained solid as the known views."""
    entities=s.data['entities']
    cut_points=[p for line in entities['intersection']['world'] for p in line['points']]
    land_height=max(p[2] for p in entities['retained']['triangles'])
    land_corners=[p for p in entities['retained']['triangles'] if abs(p[2]-land_height)<1e-5]
    near_x=min(p[0] for p in land_corners)
    far_x=max(p[0] for p in land_corners)
    shoulder=max(cut_points,key=lambda p:p[0])[2]
    outside=[min(cut_points,key=lambda p:p[1]),max(cut_points,key=lambda p:p[1])]
    middle=min(cut_points,key=lambda p:p[0])
    span=sorted(-p[1] for p in outside)
    base=[[u,0] for u in span]
    guide(s,'draft_base_ref',screen('front',[middle[0],0]),screen('left',base[1]),ink='74838d')
    s.entity('draft_base_points',dots={'left':[base[0],[0,0],base[1]]},ink='b25d26',visible=False)
    s.ink('draft_bottom','left',[base],visible=False)
    uprights=[[project(p,'left'),[-p[1],0]] for p in [*outside,middle]]
    s.ink('draft_base_drop','left',uprights,'dashed',ink='b25d26',visible=False)
    s.ink('draft_uprights','left',uprights,visible=False)

    for name,x in [('land',near_x),('back',far_x)]:
        depths=sorted({round(p[1],6) for p in land_corners if abs(p[0]-x)<1e-5})
        s.entity('draft_'+name+'_top',dots={'top':[[x,y] for y in depths]},ink='b25d26',visible=False)
        for index,y in enumerate(depths):
            guide(s,f'draft_{name}_guide{index}',screen('top',[x,y]),anchor('left',-y,'top',y),screen('left',[-y,-land_height-4]))
        upper=[[u,-land_height] for u in sorted(-y for y in depths)]
        bottom_height=shoulder if name=='land' else 0
        lower=[[p[0],-bottom_height] for p in upper]
        s.entity('draft_'+name+'_points',dots={'left':upper+lower},ink='b25d26',visible=False)
        if name=='land':
            s.ink('draft_land_cap','left',[upper],visible=False)
            s.ink('draft_land_shoulder','left',[lower],visible=False)
            s.ink('draft_land_uprights','left',[[a,b] for a,b in zip(lower,upper)],visible=False)
        else:
            s.ink('draft_back_edges','left',[[a,b] for a,b in zip(lower,upper)],'dashed',visible=False)
            s.entity('draft_back_world',world=[[[x,y,0],[x,y,land_height]] for y in depths],color='e29a55',visible=False)
    guide(s,'draft_height_ref',screen('front',[near_x,-land_height]),screen('left',[span[1],-land_height]),ink='74838d')


def enhance(data):
    s=Scene(data['id'])
    s.data=data
    data['reverse_top_depth']=True
    params=data['parameters']
    kind=params['kind']
    if kind=='prism':
        # This footprint vertex lies on the sloping part, before the raised land.
        p=[-10,-28,28+.43*(-10)]
        s.entity('walk_edge',world=[[[p[0],p[1],0],p]],color='e29a55',visible=False)
        guide(s,'walk_front',screen('top',project(p,'top')),screen('front',project(p,'front')))
        locate_side(s,p,34)
        # Keep actual cut vertices distinct from the raised, uncut right edge.
        others=[[-10,28,p[2]],[-30,0,28-.43*30]]
        for y in [-28+(12+10)*10/33,28-(12+10)*10/33]:
            others.append([12,y,28+.43*12])
        s.entity('walk_remaining',dots={'left':[project(q,'left') for q in others]},ink='b25d26',visible=False)
        prism_finish(s)
    elif kind=='cylinder':
        radius=params['radius'];x=-params['slot_half_width'];z=params['slot_height']
        y=sqrt(radius**2-x**2);p=[x,-y,z]
        guide(s,'walk_top',screen('front',project(p,'front')),screen('top',[x,-y-3]))
        s.entity('walk_top_pair',dots={'top':[[x,y],[x,-y]]},ink='b25d26',visible=False)
        locate_side(s,p,radius+5)
        upper_depth=sqrt(radius**2-params['upper_half_width']**2)
        upper_height=data['entities']['guides']['world'][0]['points'][0][2]
        side_points=[[depth,-level] for distance,level in [(y,z),(upper_depth,upper_height)] for depth in (-distance,distance)]
        s.entity('walk_remaining',dots={'left':side_points},ink='b25d26',visible=False)
    elif kind=='cone':
        x=-20.;z=params['cut_height'];length=params['cone_length']
        radius=params['radius']*(x+length)/length
        y=sqrt(radius**2-z**2);p=[x,-y,z]
        s.entity('walk_axis',paths={'front':[path([[-length,0],[0,0]],'axis')],
                                    'top':[path([[-length,0],[0,0]],'axis')]},visible=False)
        s.ink('walk_radius','front',[[[x,0],[x,radius]]],ink='b25d26',visible=False)
        ring=[[x,a,b] for a,b in circle(radius)]
        s.projected('walk_ring',[ring],views=['left'],color='e29a55',visible=False)
        guide(s,'walk_height',screen('front',[x,-z]),screen('left',[y,-z]))
        s.entity('walk_side_pair',dots={'left':[[-y,-z],[y,-z]]},ink='b25d26',visible=False)
        extent=params['radius']+5
        guide(s,'walk_miter',anchor('left',-extent,'top',extent),anchor('left',extent,'top',-extent),ink='74838d')
        guide(s,'walk_depth',screen('left',project(p,'left')),anchor('left',y,'top',-y),screen('top',project(p,'top')))
        guide(s,'walk_abscissa',screen('front',project(p,'front')),screen('top',project(p,'top')))
        s.entity('walk_top_pair',dots={'top':[[x,-y],[x,y]]},ink='b25d26',visible=False)
        sample_positions=[length*(z/params['radius']-1),-28.,-12.,0.]
        samples=[]
        for station in sample_positions:
            depth=sqrt(max(0.,(params['radius']*(station+length)/length)**2-z**2))
            samples.extend([[station,-depth],[station,depth]])
        s.entity('walk_remaining',dots={'top':samples},ink='b25d26',visible=False)
    else:
        x=params['slot_left'];z=params['slot_floor'];radius=sqrt(params['radius']**2-z**2)
        y=sqrt(radius**2-x**2);p=[x,-y,z]
        s.projected('walk_ring',[[[a,b,z] for a,b in circle(radius)]],views=['top'],color='e29a55',visible=False)
        s.ink('walk_chord','front',[[[-radius,-z],[radius,-z]]],'dashed',ink='b25d26',visible=False)
        s.entity('walk_diameter',sheet_paths=[path([screen('front',[end,-z]),screen('top',[end,0])],'dashed')
                                            for end in (-radius,radius)],ink='b25d26',visible=False)
        guide(s,'walk_top',screen('front',project(p,'front')),screen('top',[x,-y-3]))
        s.entity('walk_top_pair',dots={'top':[[x,y],[x,-y]]},ink='b25d26',visible=False)
        locate_side(s,p,params['radius']+5)
        other=params['slot_right'];other_depth=sqrt(radius**2-other**2)
        s.entity('walk_remaining',dots={'top':[[other,-other_depth],[other,other_depth]],'left':[[d,-z] for d in (-y,y,-other_depth,other_depth)]},ink='b25d26',visible=False)
    dot(s,'walk_front_point','front',project(p,'front'),'a′')
    if kind in ('prism','cylinder','sphere'):
        dot(s,'walk_top_point','top',project(p,'top'),'a')
    data['parameters']['worked_point']=p
    return data


def apply(review):
    from course_pedagogy import drawing

    chapter='intersection_plane'
    opening={
        'prism':'已知正面、水平投影，补截切后的侧面投影。',
        'cylinder':'已知正面、水平投影，补侧面投影。',
        'cone':'已知正面、侧面投影，补水平投影。',
        'sphere':'补开槽后的水平、侧面投影。水平图外圆已给出。',
    }
    cut={
        'prism':'移开切掉的材料。斜面与原来的棱柱表面相接，交界就是截交线。右边还有一块未削去的高台。',
        'cylinder':'移开切掉的材料。上部削去两侧，下部开槽。先只看下槽的一面竖壁与槽顶交接的位置。',
        'cone':'这个圆锥横放，右边接两段圆柱。移开切去的上部，先求斜弧上的一个点。',
        'sphere':'移开切掉的材料。槽有一个水平槽底和两面竖壁。先找其中一面竖壁与槽底交到球面的位置。',
    }
    for kind in opening:
        g=review.group(chapter,kind)
        original={b['id'].rsplit(':',1)[1]:b for b in g['beats']}
        g['beats']=[original['context']]
        g['beats'][0]['text']=opening[kind]

        def step(id,text,show=(),hide=(),sequence=False,focus=None):
            action=drawing(show,hide) if show or hide else {}
            if sequence:
                action=trace_in_order(show,1.2*len(show))
                action['parts'].update({key:{'visibility':0.} for key in hide})
            b=review.add(chapter,kind,id,text,action=action,focus=show if focus is None else focus)
            b['prepare_with_text']=False
            return b

        if kind=='prism':
            step('meaning','找截交线时，先找截平面与原表面共有的点。只取一个点做示范，再用同样的方法找其余点。')
        g['beats'].append(original['remove']);g['beats'][-1]['text']=cut[kind]
        if kind=='prism':
            step('guides','先选水平图下方的角点 a。它是橙色竖棱的水平投影。',['walk_edge','walk_top_point'])
            step('front-point','过 a 向上对正，到正面图的斜边为止。交点 a′ 给出了斜面切到这条竖棱的高度。',['walk_front','walk_front_point'],sequence=True)
        elif kind=='cylinder':
            step('guides','正面图里，取下槽左壁与槽顶相交的角点 a′。这个投影把前、后两个点重在一起。',['walk_front_point'])
            step('front-point','从 a′ 向下对正，与水平图的外圆相交两次。两个点都在圆柱表面，先用下方靠前的点 a 示范。',['walk_top','walk_top_pair','walk_top_point'],sequence=True)
        elif kind=='sphere':
            step('guides','先取正面图槽底左端 a′。它给出左壁的左右位置和槽底的高度，前后位置还未知。',['walk_front_point'])
            step('section-circle','按槽底高度画水平弦，两端下引定直径，再在水平图画截面圆。球面上和槽底等高的点都在这个圆上。',['walk_chord','walk_diameter','walk_ring'],sequence=True)
            step('front-point','从 a′ 向下对正，与小圆有两个交点。两点都是槽底左端在球面上的交点，先用前面的 a 示范。',['walk_top','walk_top_pair','walk_top_point'],['walk_diameter'],sequence=True)
        else:
            step('guides','在圆锥中段选一个位置。正面图从轴线量到下轮廓，这段距离是该处横截圆的半径。',['walk_axis','walk_radius'],sequence=True)
            step('section-circle','垂直圆锥轴线截一刀，侧面图正对这个截面。用刚量出的半径，以轴心为圆心画辅助圆。',['walk_ring'])
            step('points','把正面图切割线的高度平移到侧面，与辅助圆交出两个点。它们同时在锥面和切割面上。',['walk_height','walk_side_pair'],sequence=True)
            step('depth','选侧面右侧的一个点，向下到 45° 线，再向左转入水平图。这条横线给出它的前后位置。',['walk_miter','walk_depth'],sequence=True)
            step('top-point','从正面图所选位置向下对正，与横线相交。另一点左右位置相同，前后位置关于轴线对称。',['walk_abscissa','walk_top_pair'],sequence=True)
        if kind!='cone':
            step('depth','先把正面底边的高度延到侧面。再从 a 水平引到 45° 线，向上接到这条底边基线，继续画竖虚线。',['walk_base','walk_miter','walk_depth','walk_carrier'],sequence=True)
            step('points','从 a′ 向侧面引等高线。它与竖虚线的交点就是 a″。一条线给前后位置，另一条线给高度。',['walk_height','walk_left_point'],sequence=True)

        step('remaining',{
            'prism':'另一侧外角与 a′ 等高。台阶处取斜边与台阶竖边相交的下端。其余点仍由正面取高度、水平图转前后位置。',
            'cylinder':'下槽另一侧和上部切口也按同样的顺序求点。每处切口各用自己的高度，圆周给出前、后位置。',
            'cone':'从弧线开始处到圆锥底面，再选几处。按同一方法补出这些点，供下一步连线。',
            'sphere':'换到右壁，沿同一截面圆找另外两个交点。两面槽壁各有两个端点，侧面图上都在槽底高度。',
        }[kind],['walk_remaining'])
        cleanup=[key for key in review.scenes[g['scene']]['entities'] if key.startswith('walk_')]
        messages={
            'prism':'在同一个棱面内连接相邻点。跨到下一个棱面就换一段，不能把侧面图里的竖辅助线当成截交线。',
            'cylinder':'上部削切和下槽分别按同样的方法转点。同一个水平切面上的圆弧投到侧面是横线，竖壁上的母线仍是竖线。',
            'cone':'换几个沿轴线的位置重复取点，按位置顺序连成曲线。到圆柱段后，半径恒定，所以同一侧的交线沿轴线成直线。',
            'sphere':'另一侧槽壁同法求点。槽底边界来自水平截圆，两侧槽壁各有自己的交线。沿各自所在的切面连，别跨槽连接。',
        }
        step('curve',messages[kind],['intersection'],cleanup,focus=['intersection'])
        if kind=='prism':
            step('base-points','从正面图底边向右引等高线。在侧面图上，把已求的两端和中间斜边交点向下对正，标出三个底点。',['draft_base_ref','draft_base_drop','draft_base_points'],sequence=True)
            step('base-edges','连接最外两个底点作底边。再把左右两个斜边端点和中间折点，分别竖直连到各自的底点。',['draft_bottom','draft_uprights'],['draft_base_points','draft_base_ref','draft_base_drop'],sequence=True)
            step('land-depth','水平图上，高台靠斜面的那条横跨前后的边，两端各给一个前后位置。把这两个位置分别经 45° 线转到侧面。',['draft_land_top','walk_miter','draft_land_guide0','draft_land_guide1'],sequence=True)
            step('land-height','把正面图最高的横边引到侧面。等高线与两条竖虚线相交，得到高台的两个上角。下角就是已经求出的斜面端点。',['draft_height_ref','draft_land_points'],sequence=True)
            step('land-edges','先连两个上角，再连两个下角。左右各把同一条竖虚线上的上、下角相连，高台这四条边就画齐了。',['draft_land_cap','draft_land_shoulder','draft_land_uprights'],['draft_land_top','draft_land_guide0','draft_land_guide1','draft_land_points'],sequence=True)
            step('back-depth','水平图最右边还有两个角，对应高台背面两条竖棱。把两角经 45° 线转到侧面，分别与底边、高台顶线相交。',['draft_back_world','draft_back_top','draft_back_guide0','draft_back_guide1','draft_back_points'],sequence=True)
            hidden=step('back-edges','从左侧看，刚才标出的两条竖棱被前面的实体挡住。各自连接上、下端点，画成虚线。',['draft_back_edges'],['draft_back_world','draft_back_top','draft_back_guide0','draft_back_guide1','draft_back_points','draft_height_ref','walk_miter'])
            hidden['camera']={'yaw':-pi/2,'pitch':0.}
        g['beats'].append(original['answer'])
        g['beats'][-1]['action'].get('parts',{}).pop('common_points',None)
        g['beats'][-1]['text']={
            'prism':'侧面图画完了。斜边、底边和高台边界都由端点相连得到，两条背面的竖棱用虚线表示。',
            'cylinder':'补齐侧面外轮廓，按遮挡区分实线和虚线。槽口断开的外轮廓在相应位置断开。',
            'cone':'补齐俯视外轮廓和各段相接的边界，再按遮挡确定线型。',
            'sphere':'把槽底与两侧槽壁的边界放回水平、侧面图。可见处画实线，挡在材料后的线画虚线。',
        }[kind]
        if kind=='prism':
            g['beats'][-1]['action']={}
            g['beats'][-1]['focus']=[]
            g['beats'][-1]['anchor']=[]
        if kind=='prism' and 'check' in original:
            g['beats'].append(original['check'])
            g['beats'][-1]['text']='核对高台、斜面和底边。图上留下的线都对应保留部分的边界，辅助线已经擦去。'
        elif kind!='prism':
            review.lesson(chapter).setdefault('resume_aliases',{})[f'{chapter}:{kind}:check']=f'{chapter}:{kind}:answer'
