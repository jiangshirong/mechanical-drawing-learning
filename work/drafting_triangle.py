"""Flat pattern traced from 学习资料/教具/三角曲线板/实物照片.jpg.

Landmarks use a (400,260) crop offset in the original 1043×1666 photograph.
The two straight legs remove the camera skew. The long graduated leg sets
the approximate scale. All lesson placements transform this one pattern.
"""
from math import floor, sqrt


# Outer sweep, upper curl, waist and lower return of the single aperture.
LANDMARKS = [
    (185,500),(155,466),(128,430),(105,393),(85,355),(69,315),
    (55,267),(47,227),(45,197),(47,166),(54,136),(69,106),
    (91,81),(118,60),(149,45),(178,37),(206,34),(237,37),(269,46),
    (297,60),(319,81),(338,109),(352,138),(357,160),(354,178),
    (345,194),(331,204),(315,209),(298,210),(281,205),(271,194),
    (264,180),(255,168),(241,159),(225,154),(210,154),(196,159),
    (184,170),(177,186),(175,204),(177,224),(184,249),(197,273),
    (212,293),(231,309),(250,319),(266,322),(277,319),(287,310),
    (295,294),(302,284),(313,279),(325,279),(336,284),(346,297),
    (354,316),(364,349),(375,393),(384,440),(389,490),(389,537),
    (385,590),(376,637),(365,681),(354,708),(341,722),(325,730),
    (307,733),(289,731),(274,725),(264,715),(258,702),(256,686),
    (262,686),(274,693),(291,696),(307,693),(323,685),(336,669),
    (345,645),(350,618),(352,588),(350,559),(344,529),(333,501),
    (318,476),(299,454),(275,437),(251,429),(233,429),(219,433),
    (208,443),(202,456),(202,468),(207,483),(207,491),(203,499),(195,502)]
PHOTO_LEGS = [(-368,-134),(497,-174),(530,1384)]
LONG = 248.
SVG = 'assets/icons/cokai_curve_triangle.svg'


def rectify(point):
    (ax,ay),(bx,by),(cx,cy) = PHOTO_LEGS
    ex,ey,fx,fy = bx-ax,by-ay,cx-bx,cy-by
    x,y = point[0]-45, point[1]-197
    det = ex*fy-ey*fx
    return ((fy*x-fx*y)/det*LONG/sqrt(3),(ex*y-ey*x)/det*LONG)


RIM = [rectify(p) for p in LANDMARKS]
OUTLINE = [rectify(p) for p in PHOTO_LEGS]
MIN_X,MIN_Y = (min(p[k] for p in OUTLINE)-.6 for k in (0,1))
RECT = [MIN_X,MIN_Y,LONG/sqrt(3)+1.2,LONG+1.2]


def cubic(i):
    n=len(RIM)
    a,b,c,d = (RIM[(i+j)%n] for j in (-1,0,1,2))
    return b, tuple(b[k]+(c[k]-a[k])/6 for k in (0,1)), tuple(c[k]-(d[k]-b[k])/6 for k in (0,1)), c


def rim(t):
    i=floor(t)
    t-=i
    b,p,q,c=cubic(i)
    u=1-t
    return tuple(u**3*b[k]+3*u*u*t*p[k]+3*u*t*t*q[k]+t**3*c[k] for k in (0,1))


def svg_text():
    def xy(point):
        return ' '.join(f'{v:.5f}' for v in point)
    outer = 'M'+'L'.join(map(xy,OUTLINE))+'Z'
    hole = 'M'+xy(RIM[0])+''.join('C'+' '.join(map(xy,cubic(i)[1:])) for i in range(len(RIM)))+'Z'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(RECT[2]*7)}" height="{round(RECT[3]*7)}" viewBox="{xy(RECT)}">\n'
            f'<path d="{outer} {hole}" fill="#a9b9be" fill-opacity=".32" fill-rule="evenodd" '
            'stroke="#596c72" stroke-width=".48" stroke-linejoin="round"/>\n</svg>\n')


def write_svg(app):
    asset=app/SVG
    content=svg_text()
    if not asset.exists() or asset.read_text(encoding='utf8')!=content:
        asset.write_text(content,encoding='utf8')
