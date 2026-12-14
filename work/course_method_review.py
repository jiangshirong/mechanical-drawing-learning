"""Author corrections for prerequisites, sufficient givens, and visible derivation."""
import copy,math
from course_geometry import Scene,project,add,circle
from course_basic_teaching import anchor,trace_in_order
from course_cut_teaching import dot,guide,screen

def crosses(points,r=.7):
    return [[add(p,[-r,0,0]),add(p,[r,0,0])] for p in points]+[[add(p,[0,0,-r]),add(p,[0,0,r])] for p in points]

def miter(scene, key, extent):
    guide(scene,key,anchor('left',-extent,'top',extent),anchor('left',extent,'top',-extent),ink='74838d')


def intersection_construction(s):
    """A vertical generator gives x and depth; the end circle gives height."""
    sid=s.data['id'];inner=sid=='intersection_inner'
    s.data['reverse_top_depth']=True
    radius=max(R for R,_ in s.data['parameters']['pairs'])
    miter(s,'join_miter',radius+4)
    example={}
    for i,(R,r) in enumerate(s.data['parameters']['pairs']):
        tag='hole' if inner else ('outer' if i==0 else 'inner')
        k=lambda suffix:f'join_{tag}_{suffix}'
        x,y=(-.8*r,.6*r) if tag=='outer' else (-r/math.sqrt(2),r/math.sqrt(2))
        z=math.sqrt(R*R-y*y)
        signs=[1,-1] if inner else [1]
        example[tag]=[[x,y,sign*z] for sign in signs]
        dot(s,k('top'),'top',[x,y],'a')
        low,high=(-34,34) if inner else (0,50)
        s.entity(k('generator'),world=[[[x,y,high if sign>0 else low],[x,y,sign*z]] for sign in signs],color='d88b37',visible=False)
        turn=anchor('left',-y,'top',y)
        guide(s,k('depth'),screen('top',[x,y]),turn,screen('left',[-y,-low]))
        s.ink(k('vertical'),'left',[[[-y,-low],[-y,-high]]],'dashed',ink='b25d26',visible=False)
        # Trace the end view of the actual cylinder; the solid model and the
        # point construction both use the same radius.
        outline=circle(R) if inner else [[-R*math.cos(t*math.pi/96),-R*math.sin(t*math.pi/96)] for t in range(97)]
        s.ink(k('profile'),'left',[outline],ink='a07349',visible=False)
        s.entity(k('side'),dots={'left':[[-y,-sign*z] for sign in signs]},ink='b25d26',visible=False)
        guide(s,k('front'),screen('top',[x,y]),screen('front',[x,-high]))
        for n,sign in enumerate(signs):
            h=sign*z
            guide(s,k('level'+str(n)),screen('left',[-y,-h]),screen('front',[x,-h]))
        s.entity(k('result'),dots={'front':[[x,-sign*z] for sign in signs]},ink='b25d26',visible=False)
        s.entity(k('world'),world=crosses(example[tag],1.15),color='e1a149',visible=False)
    s.data['parameters']['worked_intersections']=example


def enhance(scene):
    s=Scene(scene['id']);s.data=copy.deepcopy(scene);e=s.data['entities'];sid=scene['id']
    if sid.startswith('basic_'):
        from course_basic_teaching import enhance as enhance_basic
        return enhance_basic(s.data)
    if sid in ['cut_prism','cut_cylinder','cut_cone','cut_sphere']:
        from course_cut_teaching import enhance as enhance_cut
        return enhance_cut(s.data)
    if sid in ['intersection_inner','intersection_shell']:
        # Content-only builds load the last authored scene. Recreate the
        # teaching-only layers later, after authoring the original task states.
        for key in tuple(e):
            if key.startswith('lesson_'):
                del e[key]
                s.data.get('solids',{}).pop(key,None)
        samples={}
        pairs=s.data['parameters']['pairs']
        for n,(R,r) in enumerate(pairs):
            points=[[r*math.cos(t),r*math.sin(t),sign*math.sqrt(R*R-r*r*math.sin(t)**2)] for sign in ([1,-1] if sid=='intersection_inner' else [1]) for t in [0,math.pi/4,math.pi/2,3*math.pi/4,math.pi,5*math.pi/4,3*math.pi/2,7*math.pi/4]]
            samples['outer' if sid=='intersection_shell' and n==0 else 'inner']=points
            if sid=='intersection_shell':
                key='outer_points' if n==0 else 'inner_points'
                s.projected(key,crosses(points),visible=False,color='e1a149' if n==0 else 'f2d58c')
                e[key]['world']=[line for line in e[key]['world'] if line['points'][0][1]>=-1e-7]
        s.data['parameters']['method_samples']=samples
        if sid=='intersection_inner':
            pts=samples['inner'];s.projected('special',crosses(pts[::2]),visible=False);s.projected('intermediate',crosses(pts[1::2]),visible=False)
        intersection_construction(s)
    if sid=='combination_slope':
        candidates=[]
        for key,entity in e.items():
            if key!='left_body_visible':continue
            for paths in entity.get('paths',{}).values():
                for path in paths:
                    candidates += [p for p in path.get('world_points',[]) if p is not None and p[1]<-1 and p[2]>1]
        p=max(candidates,key=lambda p:(round(p[2],3),-p[1],-p[0]));p=[float(x) for x in p]
        s.data['parameters']['method_corner']=p
        for view in ['front','top']:
            q=project(p,view)
            s.ink('known_corner_'+view,view,[[[q[0]-1,q[1]],[q[0]+1,q[1]]],[[q[0],q[1]-1],[q[0],q[1]+1]]],visible=False)
            e['known_corner_'+view]['labels']=[dict(text='p′' if view=='front' else 'p',at=[q[0]+2,q[1]-2],view=view)]
        e['known_corner_front']['world']=[dict(points=line,style='solid') for line in crosses([p],1.)]
        x,y,z=p;depth=s.data['parameters']['depth_bottom']/2;height=s.data['parameters']['height']
        s.data['reverse_top_depth']=True
        # Keep the old ids harmless when regenerating over a previous build.
        for obsolete in ['height_measure','depth_measure']:
            e.pop(obsolete,None)
        miter(s,'corner_miter',depth+4)
        guide(s,'corner_depth',screen('top',[x,y]),anchor('left',-y,'top',y),screen('left',[-y,0]))
        guide(s,'height_carrier',screen('front',[x,-z]),screen('left',[-y,-z]))
        s.ink('depth_carrier','left',[[[-y,0],[-y,-height-4]]],'dashed',ink='b25d26',visible=False)
        q=project(p,'left');s.entity('derived_corner',paths={'left':[dict(points=[[q[0]-1,q[1]],[q[0]+1,q[1]]],style='solid'),dict(points=[[q[0],q[1]-1],[q[0],q[1]+1]],style='solid')]},labels=[dict(text='p″',at=[q[0]+2,q[1]-2],view='left')],visible=False)
    return s.data

def apply(courses,scenes):
    from course_pedagogy import Review,drawing,normalize
    r=Review(courses,scenes)
    from course_basic_teaching import apply as teach_basic_solids
    teach_basic_solids(r)
    from course_cut_teaching import apply as teach_cutting
    teach_cutting(r)
    r.text('bearings:structure:size','按304查表：外径52 mm、宽15 mm，用于确定座孔和轴向空间。')
    for group in ['inner','shell']:
        prefix=f'intersection_solids:{group}:'
        method_ids=[key for key in scenes['intersection_'+group]['entities'] if key.startswith('join_')]
        def key(tag,suffix):return f'join_{tag}_{suffix}'
        def setup(tag):return [key(tag,n) for n in ['top','generator']]
        def depth(tag):return ['join_miter',key(tag,'depth'),key(tag,'vertical')]
        def level(tag):return [key(tag,'front'),key(tag,'level0')]+([key(tag,'level1')] if tag=='hole' else [])
        def ordered(ids,duration=2.4,hide=()):
            action=trace_in_order(ids,duration)
            if hide:
                for k in hide:
                    action['parts'][k]={'visibility':0.}
                    action['keyframes'][0]['parts'][k]={'visibility':0.}
            return action
        def replace(id,text,ids,action):
            beat=r.text(prefix+id,text,ids);beat['action']=action;beat['prepare_with_text']=False
        if group=='inner':
            ids=setup('hole')
            replace('one-point','在水平图的竖孔圆周上取 a。它定出一条竖直母线。',ids,ordered(ids,1.4))
            ids=depth('hole')
            replace('both-surfaces','从 a 经 45° 线转到侧面，画母线的竖直投影。',ids,ordered(ids))
            ids=[key('hole','profile'),key('hole','side')]
            r.add('intersection_solids',group,'side-hits','竖线与横孔圆周交于两点，分别在孔的上、下两侧。',after='both-surfaces',action=ordered(ids,1.55),focus=ids)
            ids=level('hole')+[key('hole','result'),key('hole','world')]
            r.add('intersection_solids',group,'front-hits','从 a 向上对正。把两个交点的高度引到正面，分别标点。',after='side-hits',action=ordered(ids,3.2),focus=ids)
            r.show(prefix+'special',['special'],[k for k in method_ids if k!='join_hole_result'])
        else:
            ids=setup('outer')+depth('outer')
            r.add('intersection_solids',group,'outer-depth','在水平图的外圆上取 a，经 45° 线转到侧面，画竖线。',after='surfaces',action=ordered(ids),focus=ids)
            ids=[key('outer','profile'),key('outer','side')]+level('outer')+[key('outer','result'),key('outer','world')]
            r.add('intersection_solids',group,'outer-height','取竖线与外圆弧的交点。引等高线，与 a 的正面对应线相交。',after='outer-depth',action=ordered(ids,3.2),focus=ids)
            ids=['outer_points']
            r.add('intersection_solids',group,'outer-points','沿外圆再取几处，照此求点。',after='outer-height',action=ordered(ids,1.3,method_ids),focus=ids)
            ids=setup('inner')+depth('inner')+[key('inner','profile'),key('inner','side')]+level('inner')+[key('inner','result'),'inner_points']
            r.add('intersection_solids',group,'inner-points','换用内孔的圆周和圆弧，同法求内壁的交点。',after='outer-points',action=ordered(ids,4.8),focus=ids)
        result=r.beat(prefix+'connect')
        cleanup=method_ids+(['special','intermediate','guides'] if group=='inner' else ['outer_points','inner_points'])
        result['action']['parts'].update({k:{'visibility':0.} for k in cleanup})
        result['action']['keyframes'][0]['parts'].update({k:{'visibility':0.} for k in cleanup})
    r.add('combination','slope','point-height','取主体顶角，从 p′ 向侧面引等高线。',after='parts',action=trace_in_order(['known_corner_front','known_corner_top','height_carrier'],1.65),focus=['known_corner_front','height_carrier'])
    ids=['corner_miter','corner_depth','depth_carrier','derived_corner']
    r.add('combination','slope','point-depth','从 p 经 45° 线转到侧面。竖线与等高线交于 p″。',after='point-height',action=trace_in_order(ids,2.55),focus=ids)['anchor']=['derived_corner']
    r.beat('combination:slope:outer')['action']['parts'].update({k:{'visibility':0.} for k in ['known_corner_front','known_corner_top','height_carrier',*ids]})
    r.text('combination:slope:outer','其余轮廓点也这样配对，再连成主体轮廓。')
    # Answer the question before drawing features that do not determine the distance.
    pair=r.group('gears','pair')['beats'];centres=r.beat('gears:pair:centres')
    pair.remove(centres);pair.insert(pair.index(r.beat('gears:pair:pitch0'))+1,centres)
    for label in ['label_df0','label_df1','label_d0','label_d1']:
        centres['action']['parts'][label]={'visibility':0.}
    for label in ['label_df0','label_df1']:
        r.beat('gears:pair:mesh')['action']['parts'][label]={'visibility':0.}
    normalize(r)
