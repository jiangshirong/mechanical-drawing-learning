extends Control
signal point_selected(world:Array)
const AxisNotation=preload("res://axis_notation.gd")
const AXIS_DASH_ENDS := [12.0,15.0,16.6,19.6]
const DASH_ENDS := [5.5,9.0]
var scene:Dictionary={}
var state:Dictionary={}
var focus:Array=[]
var view_rects:Dictionary={}
var transforms:Dictionary={}
var label_rects:Array[Rect2]=[]
var image_cache:Dictionary={}
var ink_rect:=Rect2()
var pulse:=0.0
var zoom:=1.0
var pan:=Vector2.ZERO
var exploring:=false
var dragging:=false
var protected_segments:Array=[]
var marker:Array=[]
var marker_view:=""
var moving_marker:=false
var geometry_bounds:Dictionary={}
var layout_size:=Vector2(-1,-1)
var layout_box:Array=[]
var screen_paths:Dictionary={}
var drawing_paths:Dictionary={}
var screen_zoom:=0.0
var screen_pan:=Vector2.ZERO
var pulse_sizes:Array[int]=[]
var label_background:StyleBoxFlat

func _ready()->void:
	mouse_filter=Control.MOUSE_FILTER_STOP
	clip_contents=true
	label_background=preload("res://ui_style.gd").card("e8e6dc","e8e6dc",2,0)
	resized.connect(queue_redraw)
func configure(value:Dictionary)->void:
	scene=value;zoom=1;pan=Vector2.ZERO
	drawing_paths.clear()
	dragging=false;moving_marker=false;marker_view=""
	geometry_bounds.clear();layout_size=Vector2(-1,-1)
	queue_redraw()
func update_state(value:Dictionary,selected:Array)->void:
	state=value;focus=selected;queue_redraw()
	pulse_sizes.clear()
	for id in selected:
		var e:Dictionary=scene.entities.get(id,{})
		if float(value.parts.get(id,{}).get("visibility",e.get("initial",1)))<.002:continue
		for label in e.get("labels",[]):
			var fs:=int(label.get("size",20))
			if not pulse_sizes.has(fs):pulse_sizes.append(fs)
func advance_pulse(delta:float)->void:
	var old:=pulse_scale()
	pulse+=delta
	if pulse_sizes.is_empty():return
	var current:=pulse_scale()
	for fs in pulse_sizes:
		if roundi(fs*old)!=roundi(fs*current):
			queue_redraw()
			return
func pulse_scale()->float:
	return 1.0+.08*(.5+.5*sin(pulse*4.0))
func point(value:Array)->Vector2:return Vector2(float(value[0]),float(value[1]))
func at(p:Array,view:String)->Vector2:
	var tr:Dictionary=transforms[view]
	return (view_point(p,view)-tr.centre)*tr.scale*zoom+tr.offset+pan
func view_point(p:Array,view:String)->Vector2:
	var pos:=point(p)
	if view=="top" and scene.get("reverse_top_depth",false):pos.y=-pos.y
	return pos
func sheet_point(anchor:Dictionary)->Vector2:
	return Vector2(at([anchor.x,0],anchor.x_view).x,at([0,anchor.y],anchor.y_view).y)
func tool_transform(tool:Dictionary,pose:Dictionary)->Transform2D:
	var move:Array=pose.get("move",[0,0,0])
	var scale_factor:float=transforms.front.scale*zoom
	var origin:=sheet_point(tool.sheet_origin) if tool.has("sheet_origin") else at(tool.origin,"front")
	return Transform2D(deg_to_rad(pose.get("angle",0)),Vector2.ONE*scale_factor*float(tool.get("scale",1.0)),0,
		origin+Vector2(move[0],move[1])*scale_factor)

func tool_edge_points(edge:Dictionary,value:Dictionary)->PackedVector2Array:
	var transform:=tool_transform(scene.entities[edge.owner].paper_tool,value.parts[edge.owner])
	var points:=PackedVector2Array()
	for p in edge.points:points.append(transform*Vector2(p[0],p[1]))
	return points

func bounds_for_view(view:String)->Rect2:
	if geometry_bounds.has(view):return geometry_bounds[view]
	var bounds:=Rect2();var found:=false
	for e in scene.get("entities",{}).values():
		if e.has("brace") and e.brace.view==view:
			for p in [e.brace.a,e.brace.b]:
				if not found:bounds=Rect2(view_point(p,view),Vector2.ZERO);found=true
				else:bounds=bounds.expand(view_point(p,view))
		for line in e.get("paths",{}).get(view,[]):
			for p in line.points:
				if not found:bounds=Rect2(view_point(p,view),Vector2.ZERO);found=true
				else:bounds=bounds.expand(view_point(p,view))
		for lab in e.get("labels",[]):
			if lab.view==view:
				if not found:bounds=Rect2(view_point(lab.at,view),Vector2.ZERO);found=true
				else:bounds=bounds.expand(view_point(lab.at,view))
		if e.has("image") and e.get("view","front")==view:
			var box:Array=e.get("rect",[-50,-50,100,100])
			var r:=Rect2(box[0],box[1],box[2],box[3])
			bounds=bounds.merge(r) if found else r;found=true
	geometry_bounds[view]=bounds.grow(5)
	return geometry_bounds[view]
func layout_views()->void:
	var view_box:Array=state.get("view_box",[])
	if size==layout_size and view_box==layout_box:return
	layout_size=size;layout_box=view_box
	screen_paths.clear()
	screen_zoom=0.0
	transforms.clear();view_rects.clear()
	var views:Array=scene.get("views",["front"])
	var rows:=2 if "top" in views else 1
	var cols:=2 if "left" in views else 1
	var bounds_by_view:Dictionary={}
	for i in range(views.size()):
		var view:String=views[i]
		var col:=1 if view=="left" and cols==2 else 0
		var row:=1 if view=="top" and rows==2 else 0
		var cell:=Rect2(Vector2(col*size.x/cols,row*size.y/rows),Vector2(size.x/cols,size.y/rows)).grow(-18)
		if scene.get("view_layout",{}).has(view):
			var region:Array=scene.view_layout[view]
			cell=Rect2(Vector2(region[0]*size.x,region[1]*size.y),Vector2(region[2]*size.x,region[3]*size.y)).grow(-18)
		view_rects[view]=cell
		var bounds:=bounds_for_view(view)
		if view=="front" and not view_box.is_empty():
			bounds=Rect2(view_box[0],view_box[1],view_box[2],view_box[3])
		bounds_by_view[view]=bounds
		var scale:=minf((cell.size.x-36)/maxf(bounds.size.x,1),(cell.size.y-42)/maxf(bounds.size.y,1))
		transforms[view]={"centre":bounds.get_center(),"offset":cell.get_center()+Vector2(0,8),"scale":scale}
	# Orthographic views retain identical metric scale. Drawing-only single views fit independently.
	if views.size()>1:
		# Shared horizontal and vertical ranges preserve projection correspondences.
		if bounds_by_view.has("front") and bounds_by_view.has("top"):
			var lo:=minf(bounds_by_view.front.position.x,bounds_by_view.top.position.x)
			var hi:=maxf(bounds_by_view.front.end.x,bounds_by_view.top.end.x)
			for v in ["front","top"]:
				transforms[v].centre.x=(lo+hi)*.5
				transforms[v].scale=minf(transforms[v].scale,(view_rects[v].size.x-36)/maxf(hi-lo,1))
		if bounds_by_view.has("front") and bounds_by_view.has("left") and not "left" in scene.get("independent_views",[]):
			var lo:=minf(bounds_by_view.front.position.y,bounds_by_view.left.position.y)
			var hi:=maxf(bounds_by_view.front.end.y,bounds_by_view.left.end.y)
			for v in ["front","left"]:
				transforms[v].centre.y=(lo+hi)*.5
				transforms[v].scale=minf(transforms[v].scale,(view_rects[v].size.y-42)/maxf(hi-lo,1))
		var common:=INF
		for v in transforms:
			if not v in scene.get("independent_views",[]):common=minf(common,transforms[v].scale)
		for v in transforms:
			if not v in scene.get("independent_views",[]):transforms[v].scale=common

func cache_screen_paths()->void:
	if zoom==screen_zoom and pan==screen_pan:return
	screen_zoom=zoom;screen_pan=pan
	screen_paths.clear();protected_segments.clear()
	var protect_labels:bool=scene.entities.values().any(func(entity):
		return entity.get("labels",[]).any(func(label):return not label.get("fixed",false) and not label.has("rotation")))
	for id in scene.entities:
		var e:Dictionary=scene.entities[id]
		var views:Dictionary={}
		var local:Dictionary=drawing_paths.get(id,{})
		for v in e.get("paths",{}):
			if not transforms.has(v):continue
			if not local.has(v):
				var lines:Array[PackedVector2Array]=[]
				for line in e.paths[v]:
					var vertices:=PackedVector2Array()
					for p in line.points:vertices.append(view_point(p,v))
					lines.append(vertices)
				local[v]=lines
			var tr:Dictionary=transforms[v]
			var scale_factor:float=tr.scale*zoom
			var transform:=Transform2D(Vector2(scale_factor,0),Vector2(0,scale_factor),tr.offset+pan-tr.centre*scale_factor)
			var paths:Array[PackedVector2Array]=[]
			for vertices:PackedVector2Array in local[v]:
				var points:PackedVector2Array=transform*vertices
				paths.append(points)
				if not protect_labels:continue
				for i in range(points.size()-1):
					var a:=points[i];var b:=points[i+1]
					protected_segments.append([a,b,Rect2(a,b-a).abs()])
			views[v]=paths
		drawing_paths[id]=local
		screen_paths[id]=views

func _draw()->void:
	draw_rect(Rect2(Vector2.ZERO,size),preload("res://ui_style.gd").PAPER)
	if scene.is_empty() or state.is_empty():return
	layout_views();cache_screen_paths();label_rects.clear()
	var font:=get_theme_default_font()
	for v in view_rects:
		if view_rects.size()>1:draw_string(font,view_rects[v].position+Vector2(3,17),scene.get("view_titles",{}).get(v,{"front":"正面","top":"水平","left":"侧面"}.get(v,v)),HORIZONTAL_ALIGNMENT_LEFT,-1,16,Color("69747c"))
	var text_jobs:Array=[]
	var pencil_tips:=PackedVector2Array()
	for id in scene.entities:
		var e:Dictionary=scene.entities[id]
		var pose:Dictionary=state.parts.get(id,{"visibility":float(e.get("initial",1)),"draw":1.0})
		var alpha:float=pose.get("visibility",1.0)
		if alpha<.002:continue
		var selected:bool=id in focus
		var color:=Color("c26728") if selected else Color(e.get("ink","263747"))
		color.a=alpha
		if e.has("brace"):draw_brace(at(e.brace.a,e.brace.view),at(e.brace.b,e.brace.view),e.brace.label,color)
		if e.has("patch_rect"):
			var r:Array=e.patch_rect;var v:String=e.get("view","front")
			var p:=at([r[0],r[1]],v);var q:=at([r[0]+r[2],r[1]+r[3]],v)
			draw_rect(Rect2(p,q-p),Color(1,1,1,alpha))
		if e.has("image"):
			var path:String=e.image
			if not image_cache.has(path):image_cache[path]=load("res://"+path)
			var v:String=e.get("view","front");var r:Array=e.get("rect",[-50,-50,100,100])
			var p:=at([r[0],r[1]],v);var q:=at([r[0]+r[2],r[1]+r[3]],v)
			if image_cache[path]:draw_texture_rect(image_cache[path],Rect2(p,q-p),false,Color(1,1,1,alpha))
		if e.has("paper_tool"):
			var tool:Dictionary=e.paper_tool
			var path:String=tool.image
			if not image_cache.has(path):image_cache[path]=load("res://"+path)
			var rect:Array=tool.local_rect
			draw_set_transform_matrix(tool_transform(tool,pose))
			if image_cache[path]:draw_texture_rect(image_cache[path],Rect2(rect[0],rect[1],rect[2],rect[3]),false,Color(1,1,1,alpha))
			draw_set_transform_matrix(Transform2D.IDENTITY)
		if e.has("tool_edge") and state.parts.get(e.tool_edge.owner,{}).get("visibility",0.0)>.002:
			draw_path(tool_edge_points(e.tool_edge,state),"solid",color,pose.get("draw",1.0),3.3)
		for view in e.get("paths",{}):
			if not transforms.has(view):continue
			for i in range(e.paths[view].size()):
				var line:Dictionary=e.paths[view][i]
				var pts:PackedVector2Array=screen_paths[id][view][i]
				var fraction:float=pose.get("draw",1.0)
				var tip:=draw_path(pts,line.get("style","solid"),color,fraction,float(line.get("width",2.4 if selected else 1.7)))
				if e.get("pencil_tip",false) and fraction>0.0 and fraction<1.0:pencil_tips.append(tip)
		# A transfer guide can cross view cells. Resolve each axis against the
		# same transforms as the drawing so it stays aligned at every window size.
		for line in e.get("sheet_paths",[]):
			var points:=PackedVector2Array()
			for anchor in line.points:
				points.append(sheet_point(anchor))
			var fraction:float=pose.get("draw",1)
			var tip:=draw_path(points,line.get("style","dashed"),color,fraction,1.7)
			if e.get("pencil_tip",false) and fraction>0.0 and fraction<1.0:pencil_tips.append(tip)
		if e.has("sheet_mark"):
			var mark:Vector2=sheet_point(e.sheet_mark.at)
			draw_circle(mark,3.5,color,true,-1,true)
			draw_string(font,mark+Vector2(-15,-7),e.sheet_mark.text,HORIZONTAL_ALIGNMENT_LEFT,-1,17,color)
		for view in e.get("dots",{}):
			for pos in e.dots[view]:
				var hollow:bool=e.get("hollow",false)
				draw_circle(at(pos,view),4.0,color,not hollow,1.5 if hollow else -1.0,true)
		for lab in e.get("labels",[]):text_jobs.append([lab,color,selected])
	for job in text_jobs:
		var lab:Dictionary=job[0];var v:String=lab.view
		if not transforms.has(v):continue
		var fs:int=roundi(float(lab.get("size",20))*(pulse_scale() if job[2] else 1.0))
		var p:=at(lab.at,v)+Vector2(5,-6)
		var text_size:=AxisNotation.size(font,lab.text,fs)
		var reserved:=AxisNotation.size(font,lab.text,ceili(float(lab.get("size",20))*1.08))
		if lab.has("rotation"):
			draw_set_transform(p,float(lab.rotation));AxisNotation.draw(self,font,Vector2.ZERO,lab.text,fs,job[1]);draw_set_transform(Vector2.ZERO);continue
		var r:=Rect2(p-Vector2(0,reserved.y*.8),reserved) if lab.get("fixed",false) else place_label(p-Vector2(0,reserved.y*.8),reserved)
		if lab.get("centered",false):
			r=Rect2(at(lab.at,v)-reserved*.5,reserved)
		p=r.position+Vector2(0,text_size.y*.8)
		label_rects.append(r)
		if lab.get("background",true):draw_style_box(label_background,r.grow(2))
		AxisNotation.draw(self,font,p,lab.text,fs,job[1])
	for tip in pencil_tips:draw_pencil(tip)
	if exploring and marker.size()==3:
		for v in transforms:
			var p:Array=[marker[0],-marker[2]] if v=="front" else ([marker[0],marker[1]] if v=="top" else [-marker[1],-marker[2]])
			draw_circle(at(p,v),5,Color("dc7e32"),true,-1,true)

func nearest_world(position:Vector2,unlimited:=false)->Array:
	layout_views();cache_screen_paths()
	var found:Array=[];var best:float=INF
	for id in scene.get("entities",{}):
		if float(state.get("parts",{}).get(id,{}).get("visibility",scene.entities[id].get("initial",1)))<.5:continue
		var entity:Dictionary=scene.entities[id]
		for view in entity.get("paths",{}):
			if not transforms.has(view) or (unlimited and view!=marker_view):continue
			for index in range(entity.paths[view].size()):
				var line:Dictionary=entity.paths[view][index]
				var coords:Array=line.get("pick_world_points",line.get("world_points",[]))
				var points:Array=line.get("pick_points",line.points)
				if coords.size()!=points.size():continue
				var cached:PackedVector2Array=screen_paths[id][view][index] if not line.has("pick_points") else PackedVector2Array()
				for i in range(points.size()-1):
					if coords[i]==null or coords[i+1]==null:continue
					var a:=cached[i] if not cached.is_empty() else at(points[i],view)
					var b:=cached[i+1] if not cached.is_empty() else at(points[i+1],view)
					var u:=clampf((position-a).dot(b-a)/maxf(a.distance_squared_to(b),.0001),0,1)
					var distance:=position.distance_to(a.lerp(b,u))
					if not unlimited and distance>11:continue
					if distance>best:continue
					var w:=Vector3(coords[i][0],coords[i][1],coords[i][2]).lerp(Vector3(coords[i+1][0],coords[i+1][1],coords[i+1][2]),u)
					var score:=distance
					if marker.size()==3:score+=minf(.25,w.distance_to(Vector3(marker[0],marker[1],marker[2]))*.002)
					if score<best:best=score;found=[w.x,w.y,w.z];marker_view=view
	return found

func place_label(origin:Vector2,extent:Vector2)->Rect2:
	var chosen:=Rect2(origin,extent);var best:=INF
	for offset in [Vector2.ZERO,Vector2(0,-24),Vector2(10,24),Vector2(-extent.x-10,-24),Vector2(18,-48),Vector2(-extent.x-18,36),Vector2(0,58)]:
		var candidate:=Rect2((origin+offset).clamp(Vector2(6,6),size-extent-Vector2(6,6)),extent);var score:float=candidate.position.distance_to(origin)*.1
		for previous in label_rects:
			if candidate.grow(3).intersects(previous):score+=2000
		var box:=candidate.grow(3)
		var corners:=[box.position,Vector2(box.end.x,box.position.y),box.end,Vector2(box.position.x,box.end.y)]
		for segment in protected_segments:
			if score>=best:break
			if not box.intersects(segment[2],true):continue
			if box.has_point(segment[0]) or box.has_point(segment[1]):score+=500;continue
			for i in range(4):
				if Geometry2D.segment_intersects_segment(segment[0],segment[1],corners[i],corners[(i+1)%4])!=null:score+=500;break
		if score<best:best=score;chosen=candidate
	return chosen

func draw_pencil(tip:Vector2)->void:
	var shaft:=Vector2(-.85,-.53)
	var side:=shaft.orthogonal()*3.6
	var wood:=tip+shaft*10
	var end:=tip+shaft*41
	draw_colored_polygon(PackedVector2Array([wood-side,wood+side,end+side,end-side]),Color("c78432"))
	draw_line(wood+side*.55,end+side*.55,Color("f3c06e"),1.5,true)
	draw_colored_polygon(PackedVector2Array([tip,wood+side,wood-side]),Color("c8a681"))
	draw_line(tip,tip+shaft*3,Color("30363b"),1.8,true)

func draw_path(points:PackedVector2Array,style:String,color:Color,fraction:float,width:float)->Vector2:
	if points.size()<2 or fraction<=0:return Vector2.ZERO
	var tip:=points[0]
	var available:=INF
	if fraction<1.0:
		var length:=0.0
		for i in range(points.size()-1):length+=points[i].distance_to(points[i+1])
		available=length*fraction
	var distance:=0.0
	var ends:=AXIS_DASH_ENDS if style=="axis" else DASH_ENDS
	for i in range(points.size()-1):
		var a:=points[i];var b:=points[i+1];var span:=a.distance_to(b)
		var remaining:=available-distance
		if remaining<=0:break
		if span>remaining:b=a.lerp(b,remaining/maxf(span,.001));span=remaining
		if style in ["dashed","axis"]:
			var at_distance:=0.0
			while at_distance<span:
				var period:=19.6 if style=="axis" else 9.0
				var phase:=fposmod(distance+at_distance,period)
				var slot:=0
				while slot<ends.size()-1 and phase>=ends[slot]:slot+=1
				var jump:=minf(span-at_distance,float(ends[slot])-phase)
				if slot%2==0:draw_line(a.lerp(b,at_distance/maxf(span,.001)),a.lerp(b,(at_distance+jump)/maxf(span,.001)),color,1.1,true)
				at_distance+=maxf(jump,.01)
		else:draw_line(a,b,color,width if style!="thin" else 1.0,true)
		distance+=span
		tip=b
	return tip

func draw_brace(a:Vector2,b:Vector2,value:String,color:Color)->void:
	var along:Vector2=(b-a).normalized();var out:=Vector2(-along.y,along.x)
	var middle:Vector2=(a+b)*.5
	var points:=PackedVector2Array()
	for i in range(65):
		var t:float=i/64.0
		var lift:float=10.0*sin(PI*t)+6.0*pow(maxf(0,1.0-absf(2*t-1.0)*7),2)
		points.append(a.lerp(b,t)+out*lift)
	draw_polyline(points,color,1.7,true)
	var font:=get_theme_default_font();var width:float=font.get_string_size(value,HORIZONTAL_ALIGNMENT_LEFT,-1,18).x
	var p:Vector2=middle+out*34
	var box:=Rect2(p-Vector2(width*.5+4,13),Vector2(width+8,26))
	draw_rect(box,preload("res://ui_style.gd").PAPER);draw_string(font,p+Vector2(-width*.5,6),value,HORIZONTAL_ALIGNMENT_LEFT,-1,18,color)

func _gui_input(event:InputEvent)->void:
	if not exploring:return
	if event is InputEventMouseButton:
		if event.button_index==MOUSE_BUTTON_LEFT:
			if event.pressed:
				var point:Array=nearest_world(event.position)
				if point.is_empty():
					for view in view_rects:
						if view_rects[view].has_point(event.position):
							marker_view=view
							point=nearest_world(event.position,true)
							break
				moving_marker=not point.is_empty()
				dragging=not moving_marker
				if moving_marker:marker=point;point_selected.emit(marker);queue_redraw()
			else:dragging=false;moving_marker=false
		if event.button_index==MOUSE_BUTTON_MIDDLE:
			dragging=event.pressed;moving_marker=false
		if event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
			var factor:=1.12 if event.button_index==MOUSE_BUTTON_WHEEL_UP else 1/1.12
			var old:=zoom;zoom=clampf(zoom*factor,.5,5)
			pan=(pan-event.position+size*.5)*(zoom/old)+event.position-size*.5;queue_redraw()
	if event is InputEventMouseMotion and dragging:pan+=event.relative;pan=pan.clamp(-size*.8,size*.8);queue_redraw()
	if event is InputEventMouseMotion and moving_marker:
		var point:Array=nearest_world(event.position,true)
		if not point.is_empty():marker=point;point_selected.emit(marker);queue_redraw()
