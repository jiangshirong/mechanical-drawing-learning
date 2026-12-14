"""Compare the completed views, including hidden strokes, with solid edge projections."""
import json

import numpy as np
from axonometric_supports import outlines
from build_third_views_4_2 import CHAPTER, Exercise


def check_coverage(paths, target, label):
    segments=np.array([[a,b] for line in target for a,b in zip(line,line[1:])])
    for line in paths:
        for a,b in zip(line,line[1:]):
            a,b=np.asarray(a),np.asarray(b)
            for t in np.linspace(.01,.99,max(3,int(np.linalg.norm(b-a)/.25))):
                p=a+(b-a)*t
                assert len(segments),label
                start=segments[:,0]
                delta=segments[:,1]-start
                u=np.clip(np.sum((p-start)*delta,axis=1)/np.maximum(1e-12,np.sum(delta*delta,axis=1)),0,1)
                error=np.linalg.norm(p-(start+u[:,None]*delta),axis=1).min()
                assert error<.045,(label,p,error)


def main():
    chapter=json.loads(CHAPTER.read_text(encoding='utf8'))
    for part in (1,2,3):
        exercise=Exercise(part)
        [exercise.saddle,exercise.pentagon,exercise.wedge][part-1]()
        view='side' if part==2 else 'top'
        body=exercise.body
        projections=outlines(body,{oid:'plate' for oid in body.to_mesh().run_original_id})
        geometry=projections[view]
        drawn={'solid':[],'dashed':[]}
        for key,e in exercise.s.data['entities'].items():
            if key.startswith('result_') or key=='given_frame':
                for path in e['paths']['front']:
                    if path['style'] in drawn:
                        drawn[path['style']].append(np.asarray(path['points'])-exercise.origins[view])
        for style,lines in drawn.items():
            expected=geometry.get(('plate',style),[])
            check_coverage(lines,expected,(part,style,'drawn'))
            check_coverage(expected,lines,(part,style,'solid'))
        givens=[
            {'front':['front','neck','groove'],'side':['side','shoulder']},
            {'front':['front','bend'],'top':['top','step']},
            {'front':['front','floor'],'side':['side','low']}
        ][part-1]
        for source_view,keys in givens.items():
            for style in ['solid','dashed']:
                supplied=[np.asarray(p['points'])-exercise.origins[source_view] for key in keys
                          for p in exercise.s.data['entities']['given_'+key]['paths']['front'] if p['style']==style]
                expected=projections[source_view].get(('plate',style),[])
                check_coverage(supplied,expected,(part,source_view,style,'given'))
                # An obscured edge can project exactly onto a visible contour.
                if style=='dashed':
                    supplied += [np.asarray(p['points'])-exercise.origins[source_view] for key in keys
                                 for p in exercise.s.data['entities']['given_'+key]['paths']['front'] if p['style']=='solid']
                check_coverage(expected,supplied,(part,source_view,style,'solid'))
        rows=[t for t in chapter['tasks'] if t['id']==exercise.id]
        assert len(rows)==1
        print(exercise.title,sum(len(g['beats']) for g in rows[0]['lesson']['groups']),'beats; edge visibility verified')
    assert all(t['id']!='combination-4-2-4' for t in chapter['tasks'])


if __name__=='__main__':main()
