"""Publish the chapter index after all source lessons and supplements are written."""
from collections import Counter
import json
from course_geometry import APP, write_json

MODULES = [
    ('投影基础', [('points','点的三面投影'), ('line','直线的投影'), ('plane','平面的投影')]),
    ('立体投影', [('basic_solids','基本体的投影'), ('intersection_plane','截交线'), ('intersection_solids','相贯线')]),
    ('组合体', [('combination','组合体与三视图'), ('completion','补画视图与缺漏线')]),
    ('机件表达与常用件', [('section','机件的表达方法'), ('threads','螺纹及螺纹连接'), ('gears','齿轮与滚动轴承')]),
    ('零件图', [('requirements','尺寸标注与技术要求'), ('part_drawing','综合读零件图')])
]
# Each topic takes its lessons and observations from one author file.
# Tasks can move independently, notably the two directional-view questions.
TOPICS = {
    'combination': [('形体与线面分析','combination',('slope','base')),
                    ('由立体图画三视图',None,())],
    'completion': [('补第三视图','combination',('bracket',)),('补缺漏线','combination',('missing',))],
    'section': [('局部视图与斜视图',None,()),('剖视图','section',None),('移出断面图','removed_section',None)],
    'gears': [('圆柱齿轮','gears',None),('滚动轴承','bearings',None)],
    'requirements': [('尺寸与基准','dimensions',None),('尺寸公差与配合','requirements',('hole','shaft')),
                     ('几何公差','requirements',('perpendicular','plane','parallel')),('表面粗糙度','roughness',None)]
}
ALIASES = {
    'slope':('combination','slope'), 'base':('combination','base'), 'bracket':('completion','bracket'),
    'half_section':('section','half'), 'stepped_section':('section','stepped'), 'cutting':('section','full'),
    'construction':('line','point_on_line'), 'removed_section':('section','key'),
    'dimensions':('requirements','block'), 'roughness':('requirements','symbol'), 'bearings':('gears','structure')
}


def task_destination(source, key):
    if source=='combination':
        if key.startswith('book-5-2-'):return 'section',0
        if key in ('combination-slope','combination-base'):return 'combination',0
        if key.startswith(('axonometric-','book-4-7-')):return 'combination',1
        if key.startswith(('combination-missing','combination-4-4-','book-4-5-','book-4-6-')):return 'completion',1
        return 'completion',0
    if source=='requirements':
        return 'requirements',2 if key in ('tolerance-perpendicular','tolerance-plane','tolerance-parallel') else 1
    return {'section':('section',1),'removed_section':('section',2),'gears':('gears',0),
            'bearings':('gears',1),'dimensions':('requirements',0),'roughness':('requirements',3)}.get(source,(source,0))


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def compose(key,title,raw):
    tasks,obs,groups,topics=[],[],[],[]
    aliases,scenes,sources={},{},{}
    for index,(name,source,select) in enumerate(TOPICS[key]):
        start=len(groups)
        if source:
            c=raw[source]
            sources.update(c['sources'])
            aliases.update(c['concept'].get('resume_aliases',{}))
            for g in c['concept']['groups']:
                if select is None or g['id'] in select:
                    # Disambiguate the two "meaning" buttons without changing beat IDs.
                    groups.append(dict(g,id=source+'_'+g['id']) if g['id']=='meaning' else g)
            for o in c['observations']:
                if select is None or o['id'] in select:
                    obs.append(dict(o,preview=source+'-'+o['id']))
        selected=[t for src,c in raw.items() for t in c['tasks'] if task_destination(src,t['id'])==(key,index)]
        tasks.extend(selected)
        topics.append(dict(title=name,first=start,count=len(groups)-start,tasks=[t['id'] for t in selected]))
    steps={b['id'] for g in groups for b in g['beats']}
    assert len(steps)==sum(len(g['beats']) for g in groups)
    assert len(groups)==len({g['id'] for g in groups}) and len(obs)==len({o['id'] for o in obs})
    # Each first beat supplies the whole state on entering its scene.
    initial=groups[0]['beats'][0]['setup']
    concept=dict(id=key,groups=groups,initial=initial,characters_per_second=16,busy_policy='finish',
                 resume_aliases={a:v for a,v in aliases.items() if v in steps})
    used={o['state']['scene'] for o in obs}
    for lesson in [concept]+[t['lesson'] for t in tasks]:
        used.add(lesson['initial']['scene'])
        for g in lesson['groups']:
            used.add(g['scene'])
            for b in g['beats']:
                used.add(b['scene'])
    for c in raw.values():
        scenes.update({s:f for s,f in c['scenes'].items() if s in used})
    assert set(scenes)==used
    return dict(schema_version=raw['combination']['schema_version'],id=key,title=title,scenes=scenes,
                observe=obs[0]['state'],observations=obs,concept=concept,tasks=tasks,topics=topics,sources=sources)


def graph(chapters):
    nodes,groups,edges=[],[],[]
    for row,(name,entries) in enumerate(MODULES):
        y=56+row*116
        groups.append(dict(title=name,rect=[0,y-48,992,96]))
        columns=[303,576,849] if len(entries)==3 else [371,781]
        for (key,title),x in zip(entries,columns):
            c=chapters[key]
            nodes.append(dict(id=key,title=title,example=key,order=c['order'],position=[x,y],
                              width=236 if len(entries)==3 else 374,sections=c['sections'],tasks=c['tasks']))
    def link(a,b,route=None,optional=False):
        edge={'from':a,'to':b}
        if route:edge['route']=route
        if optional:edge['kind']='recommended'
        edges.append(edge)
    link('points','line')
    link('line','plane')
    link('plane','basic_solids')
    link('basic_solids','intersection_plane')
    link('basic_solids','intersection_solids',[[384,131],[384,122],[849,122],[849,129]])
    link('basic_solids','combination',[[303,213],[303,230],[325,230],[325,245]])
    for x,k in [(576,'intersection_plane'),(849,'intersection_solids')]:
        link(k,'combination',[[x,213],[x,230],[421,230],[421,245]],True)
    link('combination','completion')
    link('combination','section')
    link('requirements','part_drawing')
    link('section','part_drawing',[[303,445],[303,456],[681,456],[681,477]])
    for x,k in [(576,'threads'),(849,'gears')]:
        link(k,'part_drawing',[[x,445],[x,465],[825,465],[825,477]],True)
    return dict(schema_version=4,extent=[992,576],groups=groups,nodes=nodes,edges=edges)


def build(app=APP):
    model=app/'模型'
    raw={f.stem:load(f) for f in sorted((model/'course').glob('*.json'))}
    chapters={}
    outputs={}
    for row,(_,entries) in enumerate(MODULES):
        for key,title in entries:
            c=dict(id=key,title=title,order=len(chapters)+1,legacy=row==0)
            if row==0:
                base={'points':'points_learning','line':'line_practice','plane':'plane_questions'}[key]
                extra='plane_extra_questions' if key=='plane' else key+'_questions'
                c.update(adapter='legacy_'+key,course=None,controller='course_host.gd',
                         observe=f'assets/examples/{key}/data.json',concept=f'模型/{key}_learning.json',
                         questions=f'模型/{base}.json',supplement=f'模型/{extra}.json')
                c['sections']=len(load(app/c['concept'])['concept'])
                c['tasks']=(1 if key=='points' else len(load(app/c['questions'])['tasks']))+len(load(app/c['supplement'])['tasks'])
            else:
                c['adapter']=['','solids','projection','section' if key=='section' else 'conventions','reading'][row]
                if key in TOPICS:
                    course=compose(key,title,raw)
                    c['course']=f'模型/navigation/{key}.json'
                    write_json(app/c['course'],course)
                else:
                    course=raw[key]
                    c['course']=f'模型/course/{key}.json'
                outputs[key]=course
                c.update(sections=len(course['concept']['groups']),tasks=len(course['tasks']))
            chapters[key]=c
    def counts(courses):
        return (Counter(t['id'] for c in courses.values() for t in c['tasks']),
                Counter(b['id'] for c in courses.values() for g in c['concept']['groups'] for b in g['beats']),
                Counter(o.get('preview',k+'-'+o['id']) for k,c in courses.items() for o in c['observations']))
    assert counts(raw)==counts(outputs)
    aliases={k:dict(chapter=ch,group=g) for k,(ch,g) in ALIASES.items()}
    redirects={t['id']:task_destination('combination',t['id'])[0] for t in raw['combination']['tasks']
               if task_destination('combination',t['id'])[0]!='combination'}
    write_json(model/'course_registry.json',dict(schema_version=2,chapters=chapters,aliases=aliases,
               task_redirects={'combination':redirects},reorganized=list(TOPICS)))
    write_json(app/'assets/knowledge_map.json',graph(chapters))
    return chapters


if __name__=='__main__':
    for k,c in build().items():print(c['order'],c['title'],c['sections'],c['tasks'])
