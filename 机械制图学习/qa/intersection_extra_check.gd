extends RefCounted

var root
var course
var input
var suffix: String
var checks: Array=[]
var pictures: Array=[]

func check(label: String, passed: bool) -> void:
	checks.append({"check":label,"passed":passed})
	if not passed:push_warning("INTERSECTION_EXTRA "+label)

func shown(key: String) -> bool:
	return float(course.player.state.parts.get(key,{}).get("visibility",0))>.01

func finish() -> void:
	for phase in ["typing","ready","playing"]:
		if course.player.phase==phase:await input.key(KEY_D)

func shot(tag: String) -> void:
	await input.frames(3)
	course.paper.queue_redraw()
	course.space.request_render()
	await RenderingServer.frame_post_draw
	var file := "intersection-extra-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",root.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func inspect_transfer(part: String, beat: Dictionary, group: String) -> void:
	var key:=group+"_sample_turn_second"
	var dot:=group+"_sample_witness"
	await input.key(KEY_D)
	check(part+" line waits for input",course.player.phase=="ready" and not shown(dot))
	await input.key(KEY_D)
	var times: Array=[]
	for frame in beat.action.keyframes:
		if float(frame.parts.get(key,{}).get("visibility",0))==1:times.append(float(frame.at))
	await input.wait_seconds(float(beat.action.duration)*(times[0]+times[-1])*.5)
	var amount: float=float(course.player.state.parts[key].draw)
	check(part+" transfer visibly draws before marking",course.player.phase=="playing" and amount>0 and amount<1 and not shown(dot))
	await shot(part+"-transfer-during")
	await input.wait_seconds(float(beat.action.duration))
	check(part+" point visible after transfer",shown(dot) and not shown(group+"_sample_front"))

func inspect_template(key:String, beat:Dictionary) -> void:
	var tag:=key.get_slice("-",2)
	await input.key(KEY_D)
	check(key+" waits before moving the tool or drawing",course.player.phase=="ready")
	var start:Dictionary=course.player.state.parts.drawing_triangle
	await input.key(KEY_D)
	await input.wait_seconds(float(beat.action.duration)*.46)
	check(key+" natural animation",course.player.phase=="playing")
	if key.begins_with("ruler-fit"):
		var current:Dictionary=course.player.state.parts.drawing_triangle
		check(key+" rigid ruler between fittings",current.move!=start.move and current.move!=beat.action.parts.drawing_triangle.move
			and not shown("template_stroke_"+tag))
		check(key+" selected part of the traced opening moves with the ruler",shown("template_edge_"+tag))
		if tag!="upper":check(key+" old tail highlighted before next stroke",shown("template_overlap_"+tag))
	else:
		var stroke:Dictionary=course.player.state.parts["template_stroke_"+tag]
		check(key+" pencil on growing line with stationary ruler",float(stroke.draw)>0 and float(stroke.draw)<1
			and course.player.state.parts.drawing_triangle==start)
		if tag!="upper":
			var previous: String="upper" if tag=="middle" else "middle"
			check(key+" old ink intact",course.player.state.parts["template_stroke_"+previous].draw==1)
		await shot("2-"+key+"-during")

func walk(part: String) -> void:
	var entry: Button=course.task_grid.get_node_or_null("CourseTask_intersection-2-46-"+part)
	check(part+" in the real task list",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):return
	await input.click(entry)
	await input.frames(4)
	var entities: Dictionary=course.scenes[course.player.state.scene].entities
	var results: Array=entities.keys().filter(func(k):return k.begins_with("result_"))
	check(part+" known first frame",course.active and course.player.current==0 and course.paper.is_visible_in_tree()
		and course.space.is_visible_in_tree() and shown("body") and not results.any(shown) and not shown("miter"))
	check(part+" source image loads",load("res://"+course.current_task.source_image) is Texture2D)
	for i in range(course.player.beats.size()):
		var beat: Dictionary=course.player.beats[i]
		var key: String=beat.id.get_slice(":",2)
		check(part+" "+key+" ordered",course.player.current==i)
		if key=="outer_upper-transfer":await inspect_transfer(part,beat,"outer_upper")
		if key.begins_with("ruler-fit-") or key.begins_with("ruler-trace-"):await inspect_template(key,beat)
		await finish()
		await input.frames(3)
		check(part+" "+key+" finalized",course.player.state==course.player.after[i])
		check(part+" "+key+" caption fits",course.stage.get_global_rect().encloses(course.caption.get_global_rect())
			and course.copy.get_content_height()<=course.copy.size.y+2
			and (not course.space.view_controls.is_visible_in_tree() or not course.caption.get_global_rect().intersects(course.space.view_controls.get_global_rect())))
		if key=="ruler-intro":
			check("five numbered points and intact triangle",shown("template_points") and shown("drawing_triangle")
				and not shown("result_outer_upper") and not course.space.is_visible_in_tree())
			await shot("2-ruler-intro")
		if key.begins_with("ruler-fit-"):
			var edge:Dictionary=entities["template_edge_"+key.get_slice("-",2)]
			for p in course.paper.tool_edge_points(edge.tool_edge,course.player.state):
				if course.caption.get_global_rect().grow(4).has_point(course.paper.global_position+p):
					check(key+" caption covers the contact edge",false)
					break
			await shot("2-"+key)
		if key=="inner_upper-transfer" and part=="2":
			check("three views restored after drafting",course.space.is_visible_in_tree() and shown("view_names")
				and shown("given_top_ring_0") and not course.player.state.has("view_box") and not shown("drawing_triangle"))
		if key in ["given","miter","outer_upper-locate","outer_upper-draw","inside","clean"]:await shot(part+"-"+key)
		if i<course.player.beats.size()-1:await input.key(KEY_D)
	check(part+" finished all and only result strokes",results.size()==(2 if part=="2" else 4) and results.all(shown)
		and not entities.keys().any(func(k):return not entities[k].initial and k not in results and shown(k))
		and course.player.phase=="complete")
	await input.click(course.space.view_controls.get_node("View_top"))
	check(part+" top button leaves answer intact",course.space.camera.global_basis.z==Vector3.UP and results.all(shown))
	await input.key(KEY_A)
	await finish()
	check(part+" restores cutaway when going back",shown("cutaway") and not shown("body"))
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(4)
	check(part+" exit to task list",not course.active and entry.is_visible_in_tree())
	await input.click(entry)
	await input.frames(4)
	check(part+" reopens without revealing answer",course.player.current==0 and not results.any(shown))
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(4)

func run(main, helper, window: String) -> void:
	root=main
	course=root.course_workspace
	input=helper
	suffix=window
	root.open_map_example("intersection_solids")
	await input.frames(5)
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(4)
	check("scope excludes part one",not course.task_grid.has_node("CourseTask_intersection-2-46-1"))
	check("earlier questions retained",course.task_grid.has_node("CourseTask_intersection-inner") and course.task_grid.has_node("CourseTask_intersection-shell"))
	for part in ["2","3","4"]:await walk(part)
	check("isolated and offscreen",root.save_path=="user://qa-intersection-extra-"+suffix+".json"
		and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var file := FileAccess.open("res://qa/intersection-extra-"+suffix+".json",FileAccess.WRITE)
	file.store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("INTERSECTION_EXTRA ",checks.size()," checks")
	root.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
