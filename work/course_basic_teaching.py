"""Teach each solid's views before introducing a separate point problem."""
from course_geometry import Scene, circle3, path, pi, project


def enhance(scene):
    s = Scene(scene['id'])
    s.data = scene
    # The model's front faces negative depth. In the unfolded horizontal
    # projection this side is farther from the front-view baseline (down).
    scene['reverse_top_depth'] = True
    e = scene['entities']
    kind = scene['parameters']['kind']
    p = scene['parameters']['surface_point']
    x, y, z = p
    radius = scene['parameters']['radius']

    if kind == 'prism':
        rim = [[-21,-15,40],[21,-15,40],[21,15,40],[-21,15,40],[-21,-15,40]]
        front = [[-21,-15,0],[21,-15,0],[21,-15,40],[-21,-15,40],[-21,-15,0]]
        side = [[-21,15,0],[-21,-15,0],[-21,-15,40],[-21,15,40],[-21,15,0]]
        p = [21,-15,20]
        scene['parameters']['surface_point'] = p
        e.pop('point_height',None)
        s.projected('point_generator', [[[p[0],p[1],0],[p[0],p[1],40]]], views=['front','left'], visible=False)
        s.entity('edge_corner', dots={'top':[project(p,'top')]}, ink='ce722c', visible=False)
    elif kind in ('cylinder','cone'):
        base_radius, height = (22,44) if kind == 'cylinder' else (24,48)
        rim = circle3(base_radius, height if kind == 'cylinder' else 0)
        front = [[-base_radius,0,0],[-base_radius,0,height],[base_radius,0,height],[base_radius,0,0]] if kind == 'cylinder' else [[-base_radius,0,0],[0,0,height],[base_radius,0,0]]
        side = [[0,a,b] for a,_,b in front]
        foot = [x,y,0] if kind == 'cylinder' else [x*base_radius/radius,y*base_radius/radius,0]
        upper = [x,y,height] if kind == 'cylinder' else [0,0,height]
        if kind=='cylinder':
            cylinder_transfer(s, foot, upper, base_radius)
            level_line = path([[-radius,-z],[radius,-z]],'dashed')
            s.entity('point_height', paths={'front':[level_line], 'left':[level_line]}, visible=False)
        else:
            s.projected('point_generator', [[foot,upper]], visible=False, ink='b25d26')
            cone_transfer(s, p)
            s.ink('apex_top','top',[[[-.75,0],[.75,0]],[[0,-.75],[0,.75]]],visible=False)
    else:
        rim = circle3(25)
        front = [[a,0,b] for a,b,_ in rim]
        side = [[0,a,b] for a,b,_ in rim]
        s.ink('point_height','front',[[[-radius,-z],[radius,-z]]],'dashed',visible=False)
        diameter = [path([anchor('front',end,'front',-z),anchor('top',end,'top',0)],'dashed') for end in [-radius,radius]]
        s.entity('diameter_transfer',sheet_paths=diameter,ink='b25d26',visible=False)
        transfer = path([anchor('front',x,'front',-z),anchor('top',x,'top',-radius-3)],'dashed')
        s.entity('point_generator',sheet_paths=[transfer],ink='b25d26',visible=False,
                 labels=[dict(text=text,at=[x+1,depth],view='top',size=16) for text,depth in [('前',-radius-3),('后',radius+3)]])
        s.entity('front_candidate',dots={'top':[project(p,'top')]},ink='b25d26',visible=False)
        s.entity('rear_candidate',dots={'top':[project([x,-y,z],'top')]},ink='b25d26',visible=False)

    for view, outline in [('front',front),('top',rim),('left',side)]:
        s.entity('view_'+view, [outline], color='d49651', visible=False, role='attention')

    if kind == 'sphere':
        # Only the upper view needs the full section circle. The opaque solid
        # naturally occludes the back of the circle in the spatial model.
        s.projected('level', [circle3(radius,z)], views=['top'], visible=False, color='d7893c')
    if kind in ('cylinder','sphere'):
        mark(s, 'given_projection', p, ['top' if kind=='cylinder' else 'front'])
    result_views = {'prism':['front','top','left'], 'cylinder':['front','left'], 'cone':['left'], 'sphere':['top']}[kind]
    mark(s, 'point', p, result_views, spatial=kind!='cone')
    if kind == 'cone':
        e['point']['world_dots'] = [p]
        for name, view, dx, dy in [('cone_front_point','front',-7,6),
                                  ('cone_top_point','top',2,1), ('point','left',-7,6)]:
            a,b = project(p,view)
            e[name]['labels'][0].update(at=[a+dx,b+dy],fixed=True,background=False)
    return scene


def anchor(x_view,x,y_view,y):
    return dict(x_view=x_view,x=x,y_view=y_view,y=y)


def cylinder_transfer(s, foot, upper, radius):
    x, depth, _ = foot
    s.entity('point_generator', world=[[foot,upper]], visible=False)
    for view in ('front','left'):
        s.ink('generator_'+view, view, [[project(foot,view),project(upper,view)]], ink='b25d26', visible=False)

    top = anchor('top',x,'top',depth)
    front_base = anchor('front',x,'front',0)
    turn = anchor('left',-depth,'top',depth)
    side_base = anchor('left',-depth,'left',0)
    extent = radius + 4
    guides = {
        'front_transfer': [top,front_base],
        'miter': [anchor('left',-extent,'top',extent),anchor('left',extent,'top',-extent)],
        'side_transfer': [top,turn,side_base],
    }
    for key, anchors in guides.items():
        style = 'solid' if key=='miter' else 'dashed'
        s.entity(key, sheet_paths=[path(anchors,style)], ink='74838d' if key=='miter' else 'b25d26', visible=False)


def cone_transfer(s, p):
    x, depth, z = p
    height_x = -11
    s.entity('cone_height_measure', brace=dict(view='front', a=[height_x,0], b=[height_x,-z],
                label=f'{z:g} mm'), visible=False, ink='b25d26')
    s.ink('point_height','front',[[[height_x,-z],project(p,'front')]],'dashed',visible=False,ink='b25d26')
    front = anchor('front',x,'front',-z)
    for name, end in [('cone_top_transfer',anchor('top',x,'top',depth)),
                      ('cone_side_transfer',anchor('left',-depth,'left',-z))]:
        s.entity(name,sheet_paths=[path([front,end],'dashed')],visible=False,ink='b25d26')
    mark(s, 'cone_front_point', p, ['front'])
    mark(s, 'cone_top_point', p, ['top'])


def line_then_point(line, point, measure=None):
    start = .19 if measure else .01
    stroke = dict(visibility=1.,draw=1.)
    frames = [dict(at=.16,parts={measure:stroke})] if measure else []
    frames.extend([dict(at=start,parts={line:dict(visibility=1.,draw=0.)}),
                   dict(at=.85,parts={line:stroke})])
    return dict(parts={line:stroke,point:stroke},keyframes=frames,duration=1.9)


def trace_in_order(ids, duration):
    hidden = {key:dict(visibility=0.,draw=0.) for key in ids}
    frames = [dict(at=0.,parts=hidden)]
    for i,key in enumerate(ids):
        start = i / len(ids)
        if i:
            frames.append(dict(at=start,parts={ids[i-1]:dict(visibility=1.,draw=1.)}))
        frames.append(dict(at=start+.01,parts={key:dict(visibility=1.,draw=0.)}))
    return dict(parts={key:dict(visibility=1.,draw=1.) for key in ids},keyframes=frames,duration=duration)


def mark(s, key, p, views, spatial=False):
    def cross_at(q):
        x,y=q
        return [path([[x-.75,y],[x+.75,y]]),path([[x,y-.75],[x,y+.75]])]

    x,y,z=p
    # A small spatial cross centred at the true point, in the x/z plane.
    cross=[[[x-1.1,y,z],[x+1.1,y,z]],[[x,y,z-1.1],[x,y,z+1.1]]] if spatial else []
    labels=[]
    for view in views:
        a,b=project(p,view)
        label={'front':'p′','top':'p','left':'p″'}[view]
        labels.append(dict(text=label,at=[a+1,b-1],view=view,size=16))
    s.entity(key,cross,paths={v:cross_at(project(p,v)) for v in views},labels=labels,visible=False,ink='b25d26',color='e99a52')


def apply(review):
    from course_pedagogy import drawing

    views = {
        'prism': [
            '从正前方看，前后方向被压到一起。前后两面的边界重合，正面投影是矩形。',
            '从上往下看，高度被压到一起。上下两面的边界重合，水平投影也是矩形。',
            '从侧面看，左右方向被压到一起。侧面投影的宽度等于棱柱的前后深度。'],
        'cylinder': [
            '从正前方看，上下圆面各积聚成一条横线，最左、最右的两条竖线围成矩形。',
            '从上往下看，上下两个圆边重合。侧面上的竖线沿视线缩成圆周上的点。',
            '从侧面看，也得到矩形。此时竖边对应圆柱的最前、最后处，和正面图取的是不同位置。'],
        'cone': [
            '从正前方看，底圆积聚成一条横线。顶点与横线两端相连，外轮廓是三角形。',
            '从上往下看，底圆仍是圆。锥顶在圆心正上方，因此投到圆心。',
            '从侧面看，底圆也积聚成横线，仍得到三角形。斜边对应的是这个方向看到的轮廓。'],
        'sphere': [
            '从正前方看，外轮廓是圆。橙线所在的平面穿过球心，正对观察方向。',
            '从上往下看，换成球的水平大圆形成外轮廓，圆的大小不变。',
            '从侧面看，外轮廓仍是同样大的圆。三个圆内都可能有球面点的投影。'],
    }
    titles={'prism':'棱柱','cylinder':'圆柱','cone':'圆锥','sphere':'球'}
    for kind, texts in views.items():
        group=review.group('basic_solids',kind)
        context=group['beats'][0]
        context['text']=f'先看空间里的{titles[kind]}。接下来依次从正前方、上方和侧面看它的投影。'
        for view in ('front','top','left'):
            context['action']['parts']['body_'+view]['visibility']=0.
        group['beats']=group['beats'][:1]

        def step(name,text,show=(),hide=(),focus=None,kind_='normal',camera=None):
            action=drawing(show,hide) if show or hide else {}
            beat=review.add('basic_solids',kind,name,text,action=action,focus=list(show if focus is None else focus),kind=kind_)
            if camera:beat['camera']=dict(yaw=camera[0],pitch=camera[1])
            return beat

        for i,(view,text,camera) in enumerate(zip(('front','top','left'),texts,((0.,0.),(0.,1.56),(-pi/2,0.)))):
            hide=['view_'+('front','top')[i-1]] if i else []
            show=['body_'+view,'view_'+view]
            if kind=='cone' and view=='top':show.append('apex_top')
            step('view-'+view,text,show,hide,camera=camera)

        if kind=='prism':
            edge_camera=(.65,.42)
            step('edges','两块平面的交界叫棱。橙色竖棱在正面、侧面都是竖线，在水平图上缩成右下角的橙点。',['point_generator','edge_corner'],['view_left'],camera=edge_camera)
            step('locate','例如 P 在这条棱的中点。正面和侧面都取竖线中点，水平投影仍在这个角点。',['point'],focus=['point','point_generator'],camera=edge_camera)
        elif kind=='cylinder':
            step('silhouette','矩形的两条竖边是曲面的轮廓，换方向就对应不同位置。它们和棱柱的棱不同，圆柱侧面没有折角。',hide=['view_left'])
            step('circle','圆柱侧面上的点，无论高低，从上往下看都落在同一个圆周上。',focus=['body_top'])
            step('given','图中的 p 是圆柱侧面上一点的水平投影。该点距底面 20 mm，求它的正面和侧面投影。',['given_projection'],kind_='problem')
            front=step('front-generator','过 p 作向上的对应线，碰到正面图的底边后，沿同一位置画到顶边。这条竖线是 P 所在母线的正面投影。',focus=['front_transfer','generator_front','point_generator'])
            front['action']=trace_in_order(['front_transfer','generator_front','point_generator'],2.7)
            side=step('side-generator','把 p 的前后位置转到侧面。向右引到 45° 转向线，再向上引到侧面图底边，沿原方向画到顶边。',focus=['side_transfer','generator_left','point_generator'])
            side['action']=trace_in_order(['miter','side_transfer','generator_left'],3.3)
            step('height','两面竖线都画好了。再在正面、侧面各画一条距底面 20 mm 的等高线。',['point_height'],focus=['point_height','generator_front','generator_left'])
            step('point','两条等高线分别与对应的竖线相交，标出 p′ 和 p″。',['point'],['front_transfer','side_transfer','miter'],focus=['point','point_generator','point_height'])
        elif kind=='cone':
            step('generator','从锥顶连到底圆上的一点，这条线始终贴着锥面，叫母线。',['point_generator'],['view_left'])
            step('given','母线上有一点距底面 20 mm。画出它的三面投影。',focus=['point_generator'],kind_='problem')
            front=step('level','正面图上，距底边 20 mm 画水平线，交母线于 p′。',focus=['cone_height_measure','point_height','cone_front_point'])
            front['anchor']=['point_height','cone_front_point']
            front['action']=line_then_point('point_height','cone_front_point','cone_height_measure')
            top=step('top-transfer','从 p′ 竖直向下引线，交水平图的母线于 p。',focus=['cone_top_transfer','cone_top_point'])
            top['action']=line_then_point('cone_top_transfer','cone_top_point')
            side=step('point','从 p′ 向右引线，与母线交于 p″。',focus=['cone_side_transfer','point'])
            side['anchor']=['cone_side_transfer']
            side['action']=line_then_point('cone_side_transfer','point')
        else:
            step('silhouette','正面圆内的一点可以来自前半球，也可以来自后半球。正面投影给出左右和高度，前后位置还要再确定。',hide=['view_left'])
            step('given','已知前半球上一点的正面投影 p′。求它的水平投影 p。',['given_projection'],kind_='problem')
            step('level','过 p′ 画水平虚线。它和轮廓圆的两个交点，就是这个高度的截面圆在正面图上的左右端。',['point_height'])
            diameter=step('diameter','从虚线的两端向下引对应线，定出小圆的左右范围。以水平图的球心为圆心，画出这个截面圆。',focus=['diameter_transfer','level'])
            diameter['action']=trace_in_order(['diameter_transfer','level'],3.0)
            candidates=step('candidates','从正面图的 p′ 竖直向下引线。引线与小圆相交两次，上方是后半球候选，下方是前半球候选。',focus=['point_generator','front_candidate','rear_candidate'])
            candidates['action']=trace_in_order(['point_generator','front_candidate','rear_candidate'],3.0)
            candidates['action']['parts']['diameter_transfer']={'visibility':0.}
            candidates['prepare_with_text']=False
            step('point','题目指定前半球。水平图展开在正面图下方，靠前的一侧在下面，因此把下面的交点标为 p。',['point'],['front_candidate','rear_candidate'],focus=['point','point_generator'])
