extends RefCounted

var root
var course
var input
var suffix: String
var checks: Array = []
var pictures: Array = []

func check(label: String, passed: bool) -> void:
	checks.append({"check":label,"passed":passed})
	if not passed:
		push_warning("SPHERE_CUT_EXTRA "+label)

func shot(tag: String) -> void:
	await input.frames(3)
	course.paper.queue_redraw()
	course.space.request_render()
	await RenderingServer.frame_post_draw
	var file := "sphere-cut-extra-"+tag+"-"+suffix+".png"
	check(tag+" saved",root.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func finish() -> void:
	for phase in ["typing","ready","playing"]:
		if course.player.phase==phase:
			await input.key(KEY_D)

func shown(key: String) -> bool:
	return float(course.player.state.parts.get(key,{}).get("visibility",0))>.01

func run(main, helper, window: String) -> void:
	root=main
	course=root.course_workspace
	input=helper
	suffix=window
	root.open_map_example("intersection_plane")
	await input.frames(5)
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(4)
	var entry: Button=course.task_grid.get_node_or_null("CourseTask_cut-sphere-2-42")
	check("question appears in chapter",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):
		report()
		return
	await input.click(entry)
	await input.frames(4)
	var entities: Dictionary=course.scenes[course.player.state.scene].entities
	var results: Array=entities.keys().filter(func(k):return k.begins_with("result_"))
	check("visible model and paper",course.active and course.space.is_visible_in_tree() and course.paper.is_visible_in_tree())
	check("clean diagram loads",load("res://"+course.current_task.source_image) is Texture2D)
	check("givens only",shown("body") and shown("given_top_circle") and shown("given_front_slot") and shown("side_datum") and not results.any(shown))
	var controls: VBoxContainer=course.space.view_controls
	check("three projection buttons fit inside model",controls.get_child_count()==3 and course.space.get_global_rect().encloses(controls.get_global_rect()) and absf(controls.get_global_rect().get_center().y-course.space.get_global_rect().get_center().y)<1 and absf(course.space.get_global_rect().end.x-controls.get_global_rect().end.x-12)<1)
	var captures := ["given","identify-walls","identify-seams","floor-circle","corners","floor-arcs","wall-ends","wall-radius","wall-arc","hidden","clean"]
	for i in range(course.player.beats.size()):
		var beat: Dictionary=course.player.beats[i]
		var key: String=beat.id.get_slice(":",2)
		check(key+" order",course.player.current==i)
		if key=="remove":
			await input.key(KEY_D)
			check("starts with uncut hemisphere",shown("uncut") and not shown("body"))
			await input.key(KEY_D)
			await input.wait_seconds(float(beat.action.duration)*.78)
			check("removed part moves away while solid",shown("removed") and shown("body") and not shown("uncut") and float(course.player.state.parts.removed.move[2])>25.0)
			await shot("remove-during")
		if key=="wall-ends":
			await input.key(KEY_D)
			check("transfer starts with side points hidden",course.player.phase=="ready" and not shown("side_wall_ends"))
			await input.key(KEY_D)
			var times: Array=[]
			for frame in beat.action.keyframes:
				if float(frame.parts.get("wall_end_0_v",{}).get("visibility",0))==1:
					times.append(float(frame.at))
			await input.wait_seconds(float(beat.action.duration)*(times[0]+times[-1])*.5)
			var amount: float=float(course.player.state.parts.get("wall_end_0_v",{}).get("draw",0))
			check("vertical guide grows before side points",course.player.phase=="playing" and amount>0 and amount<1 and not shown("side_wall_ends"))
			await shot("wall-transfer-during")
			await input.wait_seconds(float(beat.action.duration))
		await finish()
		await input.frames(2)
		check(key+" settled",course.player.state==course.player.after[i])
		check(key+" caption fits",course.stage.get_global_rect().encloses(course.caption.get_global_rect()) and course.copy.get_content_height()<=course.copy.size.y+2)
		check(key+" caption clears view buttons",not course.caption.get_global_rect().intersects(controls.get_global_rect()))
		if key=="corners":
			check("four construction intersections after circle",shown("floor_circle") and shown("top_corners") and entities.top_corners.dots.front.size()==4 and not shown("result_top_wall_0"))
		if key=="wall-ends":
			check("both transferred points now visible",shown("side_wall_ends") and not shown("result_side_wall"))
		if key=="hidden":
			check("one shared dashed segment and two visible ledges",entities.result_side_seam.paths.front[0].style=="dashed" and shown("result_side_seam") and shown("result_side_ledge_0") and shown("result_side_ledge_1"))
		if key in captures:
			await shot(key)
		if i<course.player.beats.size()-1:
			await input.key(KEY_D)
	check("solution complete",course.player.phase=="complete" and results.all(shown))
	check("all temporary guides and highlights cleared",not entities.keys().any(func(k):return not entities[k].initial and k not in results and shown(k)))
	await check_views(controls)
	await input.key(KEY_A)
	await finish()
	check("back restores auxiliary geometry",shown("miter"))
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(4)
	check("returns to chapter list",not course.active and entry.is_visible_in_tree())
	await input.click(entry)
	await input.frames(4)
	check("reopening restores only known lines",course.player.current==0 and shown("side_datum") and not results.any(shown))
	var yaw: float=course.space.yaw
	var press:=InputEventMouseButton.new()
	press.button_index=MOUSE_BUTTON_LEFT
	press.position=course.space.get_global_rect().get_center()
	press.pressed=true
	root.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new()
	move.position=press.position
	move.relative=Vector2(37,12)
	move.button_mask=MOUSE_BUTTON_MASK_LEFT
	root.get_viewport().push_input(move,true)
	await input.frames(2)
	press=press.duplicate()
	press.pressed=false
	root.get_viewport().push_input(press,true)
	check("model rotates with internal drag",not is_equal_approx(yaw,course.space.yaw))
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(3)
	await input.click(course.nav.get_node("CourseNav_observe"))
	await input.frames(3)
	await input.click(controls.get_node("View_top"))
	await input.click(course.nav.get_node("CourseNav_lessons"))
	check("model controls hidden in task list",not controls.is_visible_in_tree())
	await input.click(course.nav.get_node("CourseNav_observe"))
	await input.frames(3)
	check("observation restores chosen top view",controls.is_visible_in_tree() and course.space.camera.global_basis.z==Vector3.UP)
	check("isolated save and no-focus window",root.save_path=="user://qa-sphere-cut-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	report()

func check_views(controls: VBoxContainer) -> void:
	var space=course.space
	var authored_state: Dictionary=course.player.state.duplicate(true)
	var index: int=course.player.current
	var textures: Array=[]
	for spec in [
		["front",Vector3.BACK,Vector3.RIGHT,Vector3.UP],
		["side",Vector3.LEFT,Vector3.BACK,Vector3.UP],
		["top",Vector3.UP,Vector3.RIGHT,Vector3.FORWARD],
	]:
		var button: Button=controls.get_node("View_"+spec[0])
		check(spec[0]+" button has a distinct icon and readable label",button.icon!=null and button.icon not in textures and not button.text.is_empty())
		textures.append(button.icon)
		await input.click(button)
		await input.frames(4)
		var basis: Basis=space.camera.global_basis
		check(spec[0]+" exact orthographic direction and roll",
			space.camera.projection==Camera3D.PROJECTION_ORTHOGONAL and basis.z.is_equal_approx(spec[1])
			and basis.x.is_equal_approx(spec[2]) and basis.y.is_equal_approx(spec[3]))
		check(spec[0]+" selected exclusively",button.button_pressed and space.view_buttons.filter(func(b):return b.button_pressed).size()==1)
		check(spec[0]+" preserves the drawing and playback",course.player.current==index and course.player.state==authored_state)
		check(spec[0]+" caption clears controls after reorientation",not course.caption.get_global_rect().intersects(controls.get_global_rect()))
		await shot("view-"+spec[0])
	var top: Button=controls.get_node("View_top")
	var front: Button=controls.get_node("View_front")
	await input.click(front)
	front.grab_focus()
	await input.key(KEY_TAB)
	await input.key(KEY_TAB)
	check("tab navigates the projection buttons in order",top.has_focus())
	await input.key(KEY_SPACE)
	await input.frames(2)
	check("keyboard selects the top view",top.button_pressed and top.has_focus())
	top.release_focus()
	await input.click(controls.get_node("View_front"))
	var mouse:=InputEventMouseButton.new()
	mouse.button_index=MOUSE_BUTTON_LEFT
	mouse.position=space.get_global_rect().get_center()
	mouse.pressed=true
	root.get_viewport().push_input(mouse,true)
	var motion:=InputEventMouseMotion.new()
	motion.position=mouse.position
	motion.button_mask=MOUSE_BUTTON_MASK_LEFT
	motion.relative=Vector2(31,300)
	root.get_viewport().push_input(motion,true)
	await input.frames(2)
	check("drag reaches the exact overhead pole",space.camera.global_basis.z==Vector3.UP and top.button_pressed)
	check("camera stays finite and right-handed at the pole",space.camera.global_transform.is_finite() and is_equal_approx(space.camera.global_basis.determinant(),1.0))
	motion=motion.duplicate()
	motion.relative=Vector2(0,-40)
	root.get_viewport().push_input(motion,true)
	await input.frames(2)
	check("drag returns continuously to free view",space.pitch<PI/2 and not space.view_buttons.any(func(b):return b.button_pressed))
	mouse=mouse.duplicate()
	mouse.pressed=false
	root.get_viewport().push_input(mouse,true)
	await input.frames(2)

func report() -> void:
	var file:=FileAccess.open("res://qa/sphere-cut-extra-"+suffix+".json",FileAccess.WRITE)
	file.store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("SPHERE_CUT_EXTRA ",checks.size()," checks")
	root.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
