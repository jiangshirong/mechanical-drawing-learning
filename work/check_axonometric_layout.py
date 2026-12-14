"""Check solid dimensions, view placement and an isolated rebuild of both examples."""
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

import course_axonometric_layout as author
from axonometric_supports import support


def check_solids():
    for part in (2,3):
        body,_=support(part)
        def column(x,y):
            return [h.position[2] for h in body.ray_cast((x,y,51),(x,y,-1))]

        if part==2:
            assert body.bounding_box()==(-42,-17,0,42,17,37)
            for x in (-25,25):
                assert not column(x,0)
                assert not column(x+5.9,0)
                assert np.allclose(column(x+6.1,0),[10,0])
            assert np.allclose(column(7,10),[37,0])
            assert np.allclose(column(0,10),[25,0])
            assert np.allclose(column(0,-7),[10+10*27/19,0])
            floor_y=2-12*19/27
            assert np.isclose(column(0,floor_y)[0],25)
        else:
            assert body.bounding_box()==(-30,-20,0,30,16,40)
            for x in (-24,24):
                for y in (-10,10):
                    assert not column(x+3.4,y)
                    assert np.allclose(column(x+3.6,y),[9,0])
            assert not column(0,0)
            assert np.allclose(column(0,8),[35,22.5,11.5,0])
            assert np.allclose(column(13,0),[40,0])
            assert np.allclose(column(0,-19),[27,22.5,11.5,0])
            assert not body.ray_cast((0,-30,17),(0,30,17))


def check_course():
    course=json.loads(author.CHAPTER.read_text(encoding='utf8'))
    with TemporaryDirectory() as directory:
        root=Path(directory)
        for folder in ['assets/course_scenes','assets/course_sources']:
            (root/folder).mkdir(parents=True)
        copy=deepcopy(course)
        with patch.object(author,'APP',root):
            author.build(copy)
        assert json.loads(json.dumps(copy))==course
        for part,dimensions in [(2,[84,34,37]),(3,[60,36,40])]:
            sid=f'combination_axonometric_{part}'
            resource=Path(course['scenes'][sid])
            img=Path(f'assets/course_sources/axonometric-support-{part}.png')
            for asset in [resource,img]:
                assert (root/asset).read_bytes()==(author.APP/asset).read_bytes(),asset
            scene=json.loads((root/resource).read_text(encoding='utf8'))
            provenance=scene['provenance']
            assert sha256((author.ROOT/provenance['source']).read_bytes()).hexdigest()==provenance['sha256']
            entities=scene['entities']
            def path(key):
                return np.array(entities[key]['paths']['front'][0]['points'])
            lengths=[]
            for view in ['front','top','side']:
                lengths.append(np.ptp(path('layout_'+view),axis=0))
            length,depth,height=dimensions
            assert np.allclose(lengths,[(length,height),(length,depth),(depth,height)])
            for i in range(2):
                h,v=[path(f'depth_{i}_{leg}') for leg in 'hv']
                assert np.array_equal(h[1],v[0]) and h[1,1]==h[0,1] and v[1,0]==v[0,0]
            if part==2:
                u=-(2-12*19/27)
                assert np.allclose(path('floor_down'),[(44+u,-25),(44+u,52+u)])
                assert np.allclose(path('floor_across')[-1],[-47-6,52+u])
    print('Both solids, printed dimensions, view frames, transfers, source hashes and isolated rebuild match.')


if __name__=='__main__':
    check_solids()
    check_course()
