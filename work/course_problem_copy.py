"""Author wording for problem cards: conditions and deliverables, no solution steps.

Shared by the original author entry points and the full-course builder. Running
this file reapplies this text-only author pass to the current generated course.
Original question statements, stable IDs, actions and geometry are preserved.
"""
import json
from pathlib import Path

COPY = {
 'projection:third-A-context':'已知正面、水平投影，补侧面投影。',
 'point_on_line:height-guide-context':'求线上点 C 的投影。位置条件有两种：\n  1. 给定点C离某面的距离\n  2. 给定AC和CB的长度比例',
 'parallel:through-context':'过 A 作 EF 的平行线，画出它的三面投影。',
 'parallel:complete-lines-context':'补出平行四边形顶点 B 的水平投影。',
 'intersection:distance-context':'过 A 作 EF 的相交线，交点 B 的面距已知。画出所求线的三面投影。',
 'intersection:both-front-context':'作一线平行 AB，且与 CD、EF 相交。画出它的三面投影。',
 'horizontal:problem':'A 距 H、V、W 面分别为 15、5、10 mm。作水平线 AB 的三面投影：实长 30 mm，与 V 面夹角 30°，B 在 A 左前方。',
 'third-height:problem':'已知正面、水平投影，补侧面投影；线上点 C 距 H 面 25 mm，画出 C 的三面投影。',
 'ratio:problem':'线上点 C 满足 AC∶CB＝2∶3，画出 C 的三面投影。',
 'through-parallel:problem':'过 A 作 EF 的平行线，画出它的正面、水平投影。',
 'through-intersect:problem':'过 A 作 EF 的相交线，交点 B 距 V 面 10 mm。画出所求线的正面、水平投影。',
 'parallelogram:problem':'AC 为正平线，补全平行四边形的水平投影。',
 'transversal:problem':'作 MN 平行 AB，且与 CD、EF 相交。画出它的正面、水平投影。',
 'point-transfer:problem':'已知正面、水平投影，P 在面内。由 p′ 求 p。',
 'complete:third-problem':'已知正面、侧面投影，补水平投影。',
 'complete:problem':'补出四边形顶点 C 的水平投影。',
 'complete:parallel-context':'AC 为正平线，补全平行四边形的水平投影。',
 'in-horizontal:problem':'求面内一线，距 H 面 10 mm。画出它的正面、水平投影。',
 'in-frontal:problem':'求面内一线，距 V 面 15 mm。画出它的正面、水平投影。',
 'through-vertex:problem':'过 A 作面内水平线，画出它的正面、水平投影。',
 'in-point:problem':'求面内一点，距 H 面 15 mm、距 V 面 12 mm。画出它的正面、水平投影。',
 'quad-missing:problem':'补全四边形的水平投影。',
 'parallel-quad:problem':'AC 为正平线，补全平行四边形的水平投影。',
 'bearings:assembly:context':'确定轴承与轴、座孔的安装接触面。',
 'bearing-assembly:bearings:structure:context':'解释轴承代号 304，确定主要尺寸及装配关系。',
 'bearing-assembly:bearings:assembly:context':'补全轴承装配结构。',
 'combination:slope:context':'已知正面、水平投影，补侧面投影。',
 'combination:base:context':'已知正面、水平投影，补侧面投影。',
 'combination:bracket:context':'已知正面、侧面投影，补水平投影。',
 'combination:missing:context':'补全三个视图中的缺线。',
 'combination-slope:combination:slope:context':'已知正面、水平投影，补侧面投影。',
 'combination-base:combination:base:context':'已知正面、水平投影，补侧面投影。',
 'combination-missing:combination:missing:context':'补全各视图中的缺线。',
 'dimensions:block:context':'找出长、宽、高三个方向的主要尺寸基准。',
 'dimensions:datum:context':'找出三个方向的主要尺寸基准。',
 'dimensions-lid:dimensions:datum:context':'找出主要尺寸基准与定位尺寸。',
 'gears:single:context':'模数 3、齿数 20，计算主要圆的直径并画齿轮。',
 'gears:pair:context':'模数 4、齿数 20 和 35，求两齿轮的中心距。',
 'intersection_plane:prism:context':'按图示切割位置，补截切后的侧面投影。',
 'intersection_plane:cylinder:context':'按图示切割位置，补侧面投影。',
 'intersection_plane:cone:context':'按图示切割位置，补水平投影。',
 'intersection_plane:sphere:context':'补开槽后的水平、侧面投影。水平图外圆已给出。',
 'cut-prism:intersection_plane:prism:context':'按图示切割位置，补截切后的侧面投影。',
 'cut-cylinder:intersection_plane:cylinder:context':'按图示切割位置，补侧面投影。',
 'cut-cone:intersection_plane:cone:context':'按图示切割位置，求截交线并补全水平投影。',
 'cut-sphere:intersection_plane:sphere:context':'求槽壁与球面的交线。',
 'intersection_solids:inner:context':'补两圆柱孔相贯线的正面投影。',
 'intersection_solids:shell:context':'补内、外相贯线的正面投影。',
 'intersection-inner:intersection_solids:inner:context':'补全两圆柱孔的相贯线。',
 'intersection-shell:intersection_solids:shell:context':'补全内、外表面的相贯线。',
 'part_drawing:restore:context':'由剖视图恢复主视图的完整外形。',
 'part_drawing:lid:context':'读出表达方法、孔槽结构、尺寸和技术要求。',
 'part_drawing:shaft_section:context':'画出 A—A 断面。',
 'read-shaft:part_drawing:details:context':'指出工艺结构，画出指定位置的键槽断面。',
 'read-lid:part_drawing:lid:context':'读出表达方法、孔槽结构、尺寸和技术要求。',
 'removed_section:key:context':'画出指定位置的移出断面。',
 'removed_section:hole:context':'画出指定位置的移出断面。',
 'removed_section:compare:context':'判断哪种移出断面正确，指出错误图线。',
 'roughness:surface:context':'读出Ⅰ、Ⅱ、Ⅲ处的粗糙度要求。',
 'roughness:errors:context':'找出并改正粗糙度标注错误。',
 'roughness:quality:context':'找出表面质量要求最高的一处。',
 'roughness-surfaces:roughness:surface:context':'读出Ⅰ、Ⅱ、Ⅲ处的粗糙度要求。',
 'section:full:context':'画出全剖视图。',
 'section:half:context':'画出同时表达内、外形状的侧视图。',
 'section:local:context':'表达指定孔槽的内部结构，保留其余外形。',
 'section:stepped:context':'画出同时表达各孔的剖视图。',
 'section:rotated:context':'画出同时表达两孔的剖视图。',
 'section:combined:context':'按图示剖切路径画出剖视图。',
 'section:missing:context':'补全剖视图中缺少的图线。',
 'section-full:section:full:context':'画出规定的全剖视图。',
 'section-stepped:section:stepped:context':'画出规定的阶梯剖视图。',
 'section-rotated:section:rotated:context':'画出规定的旋转剖视图。',
 'section-combined:section:combined:context':'按图示剖切路径画出剖视图。',
 'threads:engaged:context':'画出内、外螺纹的旋合部分。',
 'threads:bolt:context':'用螺栓连接两零件，补全连接图。',
 'threads:stud:context':'用双头螺柱连接两零件，补全连接图。',
 'bolt-connect:threads:bolt:context':'补齐螺栓、螺母和垫圈。',
}

def apply(data):
    if isinstance(data,list):
        for item in data:apply(item)
    elif isinstance(data,dict):
        if data.get('kind')=='problem' or data.get('callout_kind')=='problem':
            if data.get('id') in COPY:
                data['text']=COPY[data['id']]
                if 'teaching' in data:data['teaching'].update(learner_question=data['text'],resolved_uncertainty=data['text'])
        for value in data.values():
            if isinstance(value,(list,dict)):apply(value)
        if 'beats' in data and 'text' in data:data['text']=''.join(b['text'] for b in data['beats'])
    return data

def paths():
    root=Path(__file__).resolve().parents[1]/'机械制图学习/模型'
    return [root/name for name in ['points_learning.json','line_learning.json','line_practice.json','plane_learning.json','plane_questions.json']]+sorted((root/'course').glob('*.json'))

if __name__=='__main__':
    for path in paths():
        data=json.loads(path.read_text(encoding='utf-8'));apply(data)
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
