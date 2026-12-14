"""Check sufficient conditions and geometry behind the visible construction steps."""
import json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];APP=ROOT/'机械制图学习'
def load(p):return json.loads(p.read_text(encoding='utf8'))
checks=[]
def check(name,ok):checks.append(dict(check=name,passed=bool(ok)))
def distance(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
plane=load(APP/'模型/plane_learning.json');intro=plane['scenes']['intro'];groups=plane['concept']
beats={b['id']:b for g in groups for b in g['beats']}
order=[b['id'] for g in groups for b in g['beats']]
# A parallel translation in depth preserves the complete front polygon, but not the other views.
for p in intro['points'].values():
 q=[p[0],p[1]+7,p[2]]
 check('single front cannot determine depth '+str(p),[p[0],p[2]]==[q[0],q[2]] and [p[0],p[1]]!=[q[0],q[1]])
for id,boundary,view in [('projection:front','projection:front-boundary','front'),('projection:other','projection:top-boundary','top'),('projection:side-points','projection:side-boundary','left')]:
 b=beats[id];check(id+' projects known space vertices',b['action']['type']=='space_project' and b['action']['view']==view and b['action']['vertices']==list('ABCD'))
 check(id+' points precede boundary',order.index(id)<order.index(boundary))
 check(id+' boundary does not create hidden endpoints',not beats[boundary]['action'].get('points'))
first=beats['complete:third-endpoints']['action']['targets'][0]
check('reverse transfer first vertex separated',len(beats['complete:third-endpoints']['action']['targets'])==1 and len(beats['complete:third-remaining']['action']['targets'])==2)
task=plane['scenes'][beats['complete:third-endpoints']['scene']];refs=task['refs'];a=task['points']['A']
check('reverse 45 intersection equidistant',abs(abs(refs[first['paths'][1][1]][0])-abs(refs[first['paths'][1][1]][1]))<1e-8)
check('reverse transfer preserves horizontal abscissa and side depth',refs['A_top']==[a[0],a[1]])
q=plane['scenes']['parallel-quad']['points'];A,B,C,D=[q[n] for n in 'ABCD']
check('frontal diagonal supplies same depth',abs(A[1]-C[1])<1e-7)
check('parallelogram B satisfies two parallel constraints',distance(B,[A[i]+C[i]-D[i] for i in range(3)])<1e-7)
check('C constructed before B',order.index('complete:parallel-c')<order.index('complete:parallel-b')<order.index('complete:parallel-complete'))
scenes={p.stem:load(p) for p in (APP/'assets/course_scenes').glob('*.json')}
for id in ['basic_cylinder','basic_cone']:
 s=scenes[id];p=s['parameters']['surface_point'];line=s['entities']['point_generator']['world'][0]['points']
 check(id+' surface point on displayed construction line',distance(p,line[0])+distance(p,line[-1])-distance(line[0],line[-1])<1e-7)
if True:
 s=scenes['basic_sphere'];p=s['parameters']['surface_point'];q=[p[0],-p[1],p[2]]
 check('front projection alone has two sphere candidates',p!=q and [p[0],p[2]]==[q[0],q[2]])
 check('front hemisphere condition chooses the displayed point',p[1]<0)
 chord=s['entities']['point_generator']['sheet_paths'][0]['points']
 check('sphere correspondence starts at front point and reaches both top candidates',all(a['x']==p[0] for a in chord) and chord[0]['y_view']=='front' and chord[0]['y']==-p[2] and chord[1]['y_view']=='top' and chord[1]['y']<p[1]<q[1])
 diameter=s['entities']['diameter_transfer']['sheet_paths']
 radius=s['parameters']['radius']
 check('both chord endpoints project to matching sides of the horizontal section',all(line['points'][0]['x']==line['points'][1]['x']==end and line['points'][0]['y']==-p[2] and line['points'][1]['y']==0 for line,end in zip(diameter,[-radius,radius])))
 check('unfolded top view places the front candidate lower',s['reverse_top_depth'] and -p[1]>-q[1])
for id in ['intersection_inner','intersection_shell']:
 s=scenes[id];pairs=s['parameters']['pairs']
 for key,points in s['parameters']['method_samples'].items():
  R,r=pairs[0 if key=='outer' or id=='intersection_inner' else 1]
  for i,(x,y,z) in enumerate(points):check(id+key+str(i)+' satisfies both actual surfaces',abs(x*x+y*y-r*r)<1e-7 and abs(y*y+z*z-R*R)<1e-7)
s=scenes['combination_slope'];p=s['parameters']['method_corner']
def near_segment(p,a,b):
 d=[b[k]-a[k] for k in range(2)];den=sum(x*x for x in d)
 t=max(0,min(1,sum((p[k]-a[k])*d[k] for k in range(2))/den)) if den else 0
 return distance(p,[a[k]+t*d[k] for k in range(2)])
# Construction paths must connect to actual ink in the given views.
def ink_distance(entity,view,p):
 return min(near_segment(p,a,b) for line in entity['paths'][view] for a,b in zip(line['points'],line['points'][1:]))

def sheet_anchors(entity):
 return entity['sheet_paths'][0]['points']

for scene_id in ['intersection_inner','intersection_shell']:
 join=scenes[scene_id];es=join['entities']
 for tag,pts in join['parameters']['worked_intersections'].items():
  k=lambda name:f'join_{tag}_{name}'
  x,y,_=pts[0];top=[x,y];depth=-y
  check(scene_id+tag+' initial point is on the given top-view circle',ink_distance(es['body_top'],'top',top)<.08)
  start,bend,finish=sheet_anchors(es[k('depth')]);vertical=es[k('vertical')]['paths']['left'][0]['points']
  check(scene_id+tag+' 45 degree construction preserves depth',join['reverse_top_depth'] and [start['x'],start['y']]==top and bend['x']==depth and bend['y']==y and vertical[0]==[finish['x'],finish['y']])
  check(scene_id+tag+' front projector matches the chosen top x',all(a['x']==x for a in sheet_anchors(es[k('front')])))
  for n,(_,_,z) in enumerate(pts):
   left=[depth,-z];front=[x,-z];a,b=sheet_anchors(es[k('level'+str(n))])
   check(scene_id+tag+str(n)+' side intersection lies on both drawn inputs',ink_distance(es['body_left'],'left',left)<.08 and near_segment(left,*vertical)<1e-7)
   check(scene_id+tag+str(n)+' level transfer lands on the true front curve',a['x']==depth and b['x']==x and a['y']==b['y']==-z and front in es[k('result')]['dots']['front'] and ink_distance(es['intersection'],'front',front)<.015)
for scene_id in ['intersection_inner','intersection_shell']:
 join=scenes[scene_id];es=join['entities']
 tags=['hole'] if scene_id.endswith('inner') else ['outer','inner']
 for tag,(R,r) in zip(tags,join['parameters']['pairs']):
  curves=[es[k] for k in (['lesson_hole_curve_0','lesson_hole_curve_1'] if tag=='hole' else [f'lesson_{tag}_curve'])]
  for sample in [tag,tag+'end',tag+'centre']:
   k=lambda name:f'lesson_{sample}_{name}'
   x,y=es[k('top')]['dots']['top'][0]
   start,bend=sheet_anchors(es[k('turn_h')])
   corner,foot=sheet_anchors(es[k('turn_v')])
   carrier=es[k('side_projector')]['paths']['left'][0]['points']
   check(k('transfer')+' runs from the known circle via 45° to the side carrier',
         abs(x*x+y*y-r*r)<1e-8 and [start['x'],start['y']]==[x,y]
         and bend==corner and bend['x']==foot['x']==-y and bend['y']==y
         and [foot['x'],foot['y']]==carrier[0])
   points=zip(es[k('side_dots')]['dots']['left'],es[k('front_dots')]['dots']['front'],curves)
   for i,((u,v),q,curve) in enumerate(points):
    a,b=sheet_anchors(es[k('level_'+str(i))])
    check(k('point')+str(i)+' comes from both surfaces and lands on the authored curve',
          abs(u*u+v*v-R*R)<1e-8 and u==-y and q==[x,v] and [a['x'],a['y'],b['x'],b['y']]==[u,v,x,v]
          and ink_distance(curve,'front',q)<.02)
  ring_keys=['lesson_hole_ring_0','lesson_hole_ring_1'] if tag=='hole' else ['lesson_inner_ring'] if tag=='inner' else []
  for key in ring_keys:
   check(key+' has no illustration floating in the removed half',min(y for _,y,_ in es[key]['triangles'])>=-.37)
intro=scenes['intersection_concept'];p=intro['parameters'];R,r=p['horizontal_radius'],p['vertical_radius']
check('concept highlights the closed common curve of the visible cylinders',
      all(abs(x*x+y*y-r*r)<1e-8 and abs(y*y+z*z-R*R)<1e-8 and z>0
          for x,y,z in intro['entities']['meeting']['world'][0]['points']))
s=scenes['combination_slope'];p=s['parameters']['method_corner']
x,y,z=p;es=s['entities'];a,b,c=sheet_anchors(es['corner_depth']);l,h=sheet_anchors(es['height_carrier'])
check('combination 45 degree transfer starts exactly at p',s['reverse_top_depth'] and [a['x'],a['y']]==[x,y] and b['x']==c['x']==-y and b['y']==y)
check('combination crosses the height line before its end at the real corner',h['x']>-y and l['y']==h['y']==-z and ink_distance(es['left_body_visible'],'left',[-y,-z])<1e-4)
corner,reference_end=sheet_anchors(es['miter_reference'])
first,last=sheet_anchors(es['corner_miter'])
d=s['parameters']['depth_bottom']/2
check('miter starts on the extended upper edge with space to align a ruler leg',corner['x_view']=='top' and corner['y_view']==reference_end['y_view']=='top' and corner['x']==s['parameters']['length']/2 and corner['y']==reference_end['y']==d and reference_end['x_view']==first['x_view'] and reference_end['x']>first['x'] and first==es['miter_start']['sheet_mark']['at'])
check('miter transfers the full depth at 45 degrees and contains the turn for p',first['x_view']==last['x_view']=='left' and first['y_view']==last['y_view']=='top' and first['x']==-first['y']==-d and last['x']==-last['y']==d and first['x']<b['x']==-b['y']<last['x'])
cone=scenes['basic_cone'];e=cone['entities'];x,y,z=cone['parameters']['surface_point']
front=[x,-z];top=[x,y];side=[-y,-z]
for view,pt,key in [('front',front,'cone_front_point'),('top',top,'cone_top_point'),('left',side,'point')]:
 a,b=e['point_generator']['paths'][view][0]['points']
 cross=e[key]['paths'][view]
 check('cone '+view+' mark lies on the given generator',near_segment(pt,a,b)<1e-7 and all(near_segment(pt,*stroke['points'])<1e-7 for stroke in cross))
height=e['cone_height_measure']['brace'];start,end=e['point_height']['paths']['front'][0]['points']
check('cone draws the measured height from the base to the frontal intersection',height['a'][1]==0 and height['label']=='20 mm' and height['b']==start and start[1]==end[1]==-20 and end==front)
for key,view,pt,axis in [('cone_top_transfer','top',top,'x'),('cone_side_transfer','left',side,'y')]:
 start,end=e[key]['sheet_paths'][0]['points']
 check(key+' joins the true projected endpoints', [start['x'],start['y']]==front and [end['x'],end['y']]==pt and start[axis]==end[axis] and all(start[k]=='front' and end[k]==view for k in ('x_view','y_view')))
for kind in ['prism','cylinder','cone','sphere']:
 cut=scenes['cut_'+kind];x,y,z=cut['parameters']['worked_point'];entities=cut['entities']
 for view,point in [('front',[x,-z]),('top',[x,y]),('left',[-y,-z])]:
  outlines=entities['result_'+view]['paths'][view]
  check(kind+' worked point agrees with '+view+' result',min(near_segment(point,a,b) for line in outlines for a,b in zip(line['points'],line['points'][1:]))<.03)
 turn=entities['walk_depth']['sheet_paths'][0]['points'][1]
 check(kind+' 45 degree turn preserves the point depth',cut['reverse_top_depth'] and turn['x']==-y and turn['y']==y)
 if kind!='cone':
  height=entities['walk_height']['sheet_paths'][0]['points']
  carrier=entities['walk_carrier']['paths']['left'][0]['points']
  check(kind+' side point is the intersection of the carrier and height',all(a['y']==-z for a in height) and carrier[0][0]==carrier[1][0]==-y and carrier[1][1]<-z<carrier[0][1])
for view,target in [('front',[p[0],-p[2]]),('top',[p[0],p[1]])]:
 lines=[line['points'] for id,e in s['entities'].items() if id.startswith(view+'_') for line in e.get('paths',{}).get(view,[])]
 check('constructed corner comes from known '+view,min(near_segment(target,a,b) for line in lines for a,b in zip(line,line[1:]))<1e-4)
courses={p.stem:load(p) for p in (APP/'模型/course').glob('*.json')}
for g in courses['basic_solids']['concept']['groups']:
 names=[b['id'].rsplit(':',1)[1] for b in g['beats']]
 check(g['id']+' views precede the point example',names[1:4]==['view-front','view-top','view-left'] and names[4] in ['edges','silhouette','generator'])
 for b in g['beats'][1:4]:
  view=b['id'].rsplit('-',1)[1];s=scenes[g['scene']]
  lines=s['entities']['view_'+view]['world'][0]['points']
  xy=[[p[0],-p[2]] if view=='front' else [p[0],p[1]] if view=='top' else [-p[1],-p[2]] for p in lines]
  drawing=[p for line in s['entities']['body_'+view]['paths'][view] for p in line['points']]
  check(b['id']+' highlighted spatial outline matches drawing extents',all(abs(f(p[i] for p in xy)-f(p[i] for p in drawing))<.02 for f in [min,max] for i in range(2)))
gear_pair=next(g['beats'] for g in courses['gears']['concept']['groups'] if g['id']=='pair')
gear_order=[b['id'].rsplit(':',1)[-1] for b in gear_pair]
check('gear centre distance follows pitch circles and precedes tooth circles',gear_order.index('pitch0')<gear_order.index('centres')<gear_order.index('addendum0')<gear_order.index('root0'))
shell=[b['id'] for g in courses['intersection_solids']['concept']['groups'] for b in g['beats']]
check('both wall point sets precede curves',shell.index('intersection_solids:shell:outer-points')<shell.index('intersection_solids:shell:inner-points')<shell.index('intersection_solids:shell:connect'))
for c in ['basic_solids','combination']:
 for g in courses[c]['concept']['groups']:
  for b in g['beats']:
   if b['id'].endswith(':point-depth'):check('new derived point waits for action',not b.get('prepare_with_text'))
path=APP/'qa/course-method-geometry.json';path.write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf8')
bad=[c for c in checks if not c['passed']];print(json.dumps({'checks':len(checks),'failures':bad},ensure_ascii=False));assert not bad,bad
