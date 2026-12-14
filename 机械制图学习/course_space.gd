extends SubViewportContainer
const SurfaceNormals=preload("res://surface_normals.gd")
const UI=preload("res://ui_style.gd")
const POLE:=PI/2
const PROJECTION_VIEWS:=[
	["front","正视","正视图",Vector2.ZERO],
	["side","左视","侧视图（从左侧看）",Vector2(-PI/2,0)],
	["top","俯视","俯视图（从正上方看）",Vector2(0,PI/2)],
]
signal point_selected(world:Array)
signal projection_view_selected
var viewport:SubViewport
var world:Node3D
var camera:Camera3D
var view_controls:VBoxContainer
var view_buttons:Array[Button]=[]
var pools:Dictionary={}
var active_scene:=""
var yaw:=.65
var pitch:=.42
var radius:=.15
var centre:=Vector3.ZERO
var dragging:=false
var enabled:=true
var state:Dictionary={}
var scene:Dictionary={}
var focus:Array=[]
var marker:MeshInstance3D
var picking_enabled:=false
var drag_distance:=0.0
var environment:Environment
var light_rig:Node3D
var key_light:DirectionalLight3D

func _ready()->void:
	stretch=true;mouse_filter=Control.MOUSE_FILTER_STOP
	viewport=SubViewport.new();viewport.own_world_3d=true;viewport.render_target_update_mode=SubViewport.UPDATE_ONCE;viewport.msaa_3d=Viewport.MSAA_4X;add_child(viewport)
	viewport.transparent_bg=true
	UI.model_backdrop(self)
	world=Node3D.new();viewport.add_child(world)
	var env:=WorldEnvironment.new();environment=Environment.new()
	environment.background_mode=Environment.BG_COLOR;environment.background_color=UI.MODEL
	environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;environment.ambient_light_color=Color.WHITE;environment.ambient_light_energy=.32
	environment.ssao_enabled=true;environment.ssao_intensity=.4;environment.ssao_power=.7
	environment.ssao_detail=0.0;environment.ssao_horizon=.2;environment.ssao_light_affect=.05;environment.ssao_sharpness=.95
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_HIGH,false,.5,4,50,300)
	env.environment=environment;world.add_child(env)
	# Camera-relative studio light keeps every orbit readable. Local ambient
	# occlusion adds soft cavity shading without shadow-map acne on millimetre solids.
	light_rig=Node3D.new();world.add_child(light_rig)
	key_light=DirectionalLight3D.new();key_light.rotation_degrees=Vector3(-35,-35,0);key_light.light_energy=.7;light_rig.add_child(key_light)
	var fill:=DirectionalLight3D.new();fill.rotation_degrees=Vector3(10,50,0);fill.light_energy=.22;light_rig.add_child(fill)
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.near=.0001;camera.far=20;world.add_child(camera)
	marker=MeshInstance3D.new();var ball:=SphereMesh.new();ball.radius=.0018;ball.height=.0036;marker.mesh=ball;marker.material_override=material("df8438",1,true);marker.material_override.no_depth_test=true;marker.material_override.render_priority=127;world.add_child(marker);marker.hide()
	build_view_controls()
	resized.connect(update_camera)
	visibility_changed.connect(request_render)

func build_view_controls()->void:
	view_controls=UI.projection_controls(self)
	view_controls.name="ProjectionViews"
	for view in PROJECTION_VIEWS:
		var button:=Button.new()
		button.name="View_"+view[0]
		button.text=view[1]
		button.tooltip_text=view[2]
		UI.view_button(button,view[0])
		button.pressed.connect(select_projection.bind(view[3]))
		view_controls.add_child(button)
		view_buttons.append(button)

func select_projection(angles:Vector2)->void:
	dragging=false
	yaw=angles.x
	pitch=angles.y
	update_camera()
	projection_view_selected.emit()

func accepts_projection_key(event:InputEventKey)->bool:
	if not view_controls.is_visible_in_tree():return false
	if event.is_action("ui_focus_next") or event.is_action("ui_focus_prev"):return true
	var focused:=get_viewport().gui_get_focus_owner()
	return event.is_action("ui_accept") and focused is Button and view_buttons.has(focused)

func request_render()->void:
	if is_visible_in_tree():
		viewport.render_target_update_mode=SubViewport.UPDATE_ONCE
func xyz(p:Array)->Vector3:return Vector3(p[0],p[2],-p[1])*.001
func material(color:String,alpha:=1.0,unshaded:=false)->StandardMaterial3D:
	var m:=StandardMaterial3D.new();m.albedo_color=Color(color);m.albedo_color.a=alpha;m.cull_mode=BaseMaterial3D.CULL_DISABLED
	m.roughness=.72;m.metallic_specular=.25
	if unshaded:m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	if alpha<1:m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	return m
func configure(value:Dictionary)->void:
	scene=value;active_scene=value.id
	for id in pools:pools[id].root.visible=id==active_scene
	if not pools.has(active_scene):
		var root:=Node3D.new();world.add_child(root);var nodes:Dictionary={};var positions:Array[Vector3]=[]
		for id in value.entities:
			var e:Dictionary=value.entities[id];var entity:=Node3D.new();root.add_child(entity);var draws:Array=[]
			var fit_subject:bool=float(e.get("opacity",1))>=.5 and e.get("role","")!="attention"
			var triangles:=PackedVector3Array()
			var surface:ArrayMesh
			if e.has("model"):
				var packed=load("res://"+e.model)
				if packed:
					var model=packed.instantiate();entity.add_child(model)
					# Exported original GLBs already use engine metres.
					if fit_subject:collect_bounds(model,positions)
			if e.has("triangles"):
				for p in e.triangles:
					var vertex:=xyz(p)
					triangles.append(vertex)
					if fit_subject:positions.append(vertex)
				surface=ArrayMesh.new()
				var item:=MeshInstance3D.new();item.mesh=surface;item.material_override=material(e.get("color","6d9cba"));entity.add_child(item)
			for p in e.get("world_dots",[]):
				var ball:=SphereMesh.new();ball.radius=.0012;ball.height=.0024
				var item:=MeshInstance3D.new();item.mesh=ball;item.position=xyz(p)
				item.material_override=material(e.get("color","df8438"),1,true);entity.add_child(item)
				if fit_subject:positions.append(xyz(p))
			for note in e.get("world_labels",[]):
				var label:=Label3D.new();label.text=note.text;label.position=xyz(note.at)
				label.font=load("res://assets/fonts/msyh.ttc");label.font_size=42;label.pixel_size=.0001
				label.modulate=Color(e.get("color","dbe5e8"));label.no_depth_test=note.get("overlay",false)
				if note.has("rotation"):
					var angles:Array=note.rotation
					label.rotation_degrees=Vector3(angles[0],angles[1],angles[2])
				else:label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
				entity.add_child(label)
			for line in e.get("world",[]):
				var vertices:=PackedVector3Array()
				for p in line.points:
					vertices.append(xyz(p))
					if fit_subject:positions.append(xyz(p))
				if vertices.size()<2:continue
				var immediate:=ImmediateMesh.new();var item:=MeshInstance3D.new();item.mesh=immediate;item.material_override=material(e.get("color","c78341"),1,true);entity.add_child(item);draws.append({"mesh":immediate,"vertices":vertices,"last":-1.0})
			var materials:Array=[]
			collect_materials(entity,materials,e.get("color","6d9cba"))
			var faces:=PackedVector3Array();collect_faces(entity,faces)
			# Preserve picking and framing even for geometry first shown in a later beat.
			for i in range(0,triangles.size(),3):
				faces.append(triangles[i]);faces.append(triangles[i+2]);faces.append(triangles[i+1])
			var entity_bounds:=AABB()
			if not faces.is_empty():
				entity_bounds=AABB(faces[0],Vector3.ZERO)
				for point in faces:entity_bounds=entity_bounds.expand(point)
			nodes[id]={"root":entity,"draws":draws,"materials":materials,"faces":faces,"bounds":entity_bounds,
				"pending_triangles":triangles,"surface":surface,
				"closed":value.get("solids",{}).has(id),"pose":{},"selected":false}
		var box:=AABB(Vector3.ZERO,Vector3.ZERO)
		if not positions.is_empty():
			box=AABB(positions[0],Vector3.ZERO)
			for p in positions:box=box.expand(p)
		pools[active_scene]={"root":root,"nodes":nodes,"bounds":box}
	var bounds:AABB=pools[active_scene].bounds;centre=bounds.get_center();radius=maxf(bounds.size.length()*.55,.04)
	# Authored dimensions are millimetres; AO range must follow model scale.
	environment.ssao_radius=radius*.5
	reset_camera()
func collect_bounds(node:Node,points:Array[Vector3])->void:
	if node is MeshInstance3D:
		var box:AABB=node.get_aabb()
		for i in range(8):points.append(node.global_transform*box.get_endpoint(i))
	for child in node.get_children():collect_bounds(child,points)
func collect_faces(node:Node,points:PackedVector3Array)->void:
	if node is MeshInstance3D:
		for p in node.mesh.get_faces():points.append(node.global_transform*p)
	for child in node.get_children():collect_faces(child,points)
func collect_materials(node:Node,out:Array,color:String)->void:
	if node is MeshInstance3D:
		if not node.material_override:node.material_override=material(color)
		out.append(node.material_override)
	for child in node.get_children():collect_materials(child,out,color)
func set_marker(value:Array)->void:
	var shown:=picking_enabled and value.size()==3
	var marker_pos:=xyz(value) if shown else marker.position
	if marker.visible==shown and marker.position==marker_pos:return
	marker.visible=shown
	marker.position=marker_pos
	request_render()
func pick(position:Vector2)->void:
	if not picking_enabled or not pools.has(active_scene):return
	var origin:=camera.project_ray_origin(position);var direction:=camera.project_ray_normal(position)
	var hit:Variant=null;var distance:=INF
	for node in pools[active_scene].nodes.values():
		if not node.root.visible:continue
		var inverse:Transform3D=node.root.global_transform.affine_inverse()
		var local_origin:Vector3=inverse*origin;var local_direction:Vector3=inverse.basis*direction
		var faces:PackedVector3Array=node.faces
		for i in range(0,faces.size(),3):
			var p=Geometry3D.ray_intersects_triangle(local_origin,local_direction,faces[i],faces[i+1],faces[i+2])
			if p==null:continue
			p=node.root.global_transform*p
			if origin.distance_to(p)<distance:distance=origin.distance_to(p);hit=p
	if hit!=null:point_selected.emit([hit.x*1000,-hit.z*1000,hit.y*1000])
func reset_camera()->void:
	yaw=.65;pitch=.42;update_camera()
func update_camera()->void:
	if not camera:return
	pitch=clampf(pitch,-POLE,POLE)
	var horizontal:=cos(pitch) if absf(pitch)<POLE else 0.0
	var back:=Vector3(sin(yaw)*horizontal,sin(pitch),cos(yaw)*horizontal)
	# The camera's horizontal axis stays defined when it points straight down or up.
	var right:=Vector3(cos(yaw),0,-sin(yaw))
	camera.transform=Transform3D(Basis(right,back.cross(right),back),centre+back*radius*4)
	camera.size=radius*2.25*maxf(1.0,size.y/maxf(size.x,1))
	camera.near=maxf(radius*.02,.0001);camera.far=radius*9
	light_rig.basis=camera.global_basis
	for i in range(view_buttons.size()):
		var angles:Vector2=PROJECTION_VIEWS[i][3]
		var same_direction:=is_equal_approx(pitch,angles.y) and (is_equal_approx(angles.y,POLE) or is_zero_approx(angle_difference(yaw,angles.x)))
		if view_buttons[i].button_pressed!=same_direction:
			view_buttons[i].set_pressed_no_signal(same_direction)
	request_render()
func update_state(value:Dictionary,selected:Array)->void:
	state=value;focus=selected
	if not pools.has(active_scene):return
	var changed:=false
	for id in pools[active_scene].nodes:
		var node:Dictionary=pools[active_scene].nodes[id]
		if node.materials.is_empty():continue
		var entity:Dictionary=scene.entities[id]
		var pose:Dictionary=value.parts.get(id,{"visibility":float(entity.get("initial",1)),"draw":1.0})
		var highlighted:bool=id in selected
		if node.pose==pose and node.selected==highlighted:continue
		node.pose=pose;node.selected=highlighted
		changed=true
		node.root.visible=float(pose.get("visibility",1))>.001
		if node.root.visible and not node.pending_triangles.is_empty():
			node.surface.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,SurfaceNormals.arrays(node.pending_triangles))
			node.pending_triangles=PackedVector3Array()
		node.root.position=xyz(pose.get("move",[0,0,0]));node.root.rotation.y=deg_to_rad(float(pose.get("angle",0)))
		var amount:float=pose.get("draw",1)
		for line in node.draws:
			if is_equal_approx(line.last,amount):continue
			line.last=amount;line.mesh.clear_surfaces()
			if amount<=0:continue
			var vertices:PackedVector3Array=line.vertices
			var last:=int((vertices.size()-1)*amount)
			line.mesh.surface_begin(Mesh.PRIMITIVE_LINE_STRIP)
			for i in range(mini(last+1,vertices.size())):line.mesh.surface_add_vertex(vertices[i])
			if last<vertices.size()-1:line.mesh.surface_add_vertex(vertices[last].lerp(vertices[last+1],fposmod((vertices.size()-1)*amount,1)))
			line.mesh.surface_end()
		var pigment:String=entity.get("color","6d9cba")
		var color:=Color("d49651") if highlighted else Color("70a7ae" if pigment=="6d9cba" else pigment)
		color.a=float(pose.get("visibility",1))*float(entity.get("opacity",1))
		var translucent:=color.a<.999
		for m in node.materials:
			m.albedo_color=color
			m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA if translucent else BaseMaterial3D.TRANSPARENCY_DISABLED
			m.cull_mode=BaseMaterial3D.CULL_BACK if node.closed and not translucent else BaseMaterial3D.CULL_DISABLED
	if changed:request_render()
func _gui_input(event:InputEvent)->void:
	if not enabled:return
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT:
		if event.pressed:drag_distance=0
		elif dragging and drag_distance<6:pick(event.position)
		dragging=event.pressed
	if event is InputEventMouseMotion and dragging:
		drag_distance+=event.relative.length()
		yaw-=event.relative.x*.008;pitch+=event.relative.y*.008;update_camera()
		accept_event()
