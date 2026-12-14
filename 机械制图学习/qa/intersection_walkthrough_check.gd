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
		push_warning("INTERSECTION_WALKTHROUGH "+label)

func shown(key: String) -> bool:
	return float(course.player.state.parts.get(key,{}).get("visibility",0))>.01

func finish() -> void:
	for phase in ["typing","ready","playing"]:
		if course.player.phase==phase:
			await input.key(KEY_D)

func shot(tag: String) -> void:
	await input.frames(3)
	course.paper.queue_redraw()
	course.space.request_render()
	await RenderingServer.frame_post_draw
	var file := "intersection-walkthrough-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",root.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func inspect_transfer(beat: Dictionary, tag: String, stroke: String, dot: String) -> void:
	await input.key(KEY_D)
	check(tag+" waits for drawing",course.player.phase=="ready" and not shown(dot))
	await input.key(KEY_D)
	var times: Array=[]
	for frame in beat.action.keyframes:
		if float(frame.parts.get(stroke,{}).get("visibility",0))==1:
			times.append(float(frame.at))
	await input.wait_seconds(float(beat.action.duration)*(times[0]+times[-1])*.5)
	var amount: float=float(course.player.state.parts[stroke].draw)
	check(tag+" guide grows before point",course.player.phase=="playing" and amount>0 and amount<1 and not shown(dot))
	await shot(tag+"-during")
	await input.wait_seconds(float(beat.action.duration))
	check(tag+" point visible when construction ends",shown(dot))

func run(main, helper, window: String) -> void:
	root=main
	course=root.course_workspace
	input=helper
	suffix=window
	root.open_map_example("intersection_solids")
	await input.frames(5)
	await input.click(course.nav.get_node("CourseNav_concept"))
	await input.frames(5)
	check("opens on the definition and hides the paper",course.active and course.player.current==0 and not course.paper.is_visible_in_tree())
	var captures := ["meaning-context","meaning-line","meaning-projection","inner-context","inner-vertical-hole",
		"inner-horizontal-hole","inner-surfaces","inner-miter","inner-side-hits","inner-front-hits","inner-special",
		"inner-middle","inner-connect","inner-visible","shell-context","shell-surfaces","shell-outer-height",
		"shell-outer-connect","shell-inner-surfaces","shell-inner-height","shell-visible"]
	for i in range(course.player.beats.size()):
		var beat: Dictionary=course.player.beats[i]
		var tag: String=beat.id.get_slice(":",1)+"-"+beat.id.get_slice(":",2)
		check(tag+" order",course.player.current==i)
		match tag:
			"meaning-context":
				check("cylinders start separated",course.player.state.parts.vertical.move[2]==25.0 and not shown("meeting"))
				await input.key(KEY_D)
				await input.key(KEY_D)
				await input.wait_seconds(float(beat.action.duration)*.48)
				var z: float=course.player.state.parts.vertical.move[2]
				check("cylinder moves naturally before curve",course.player.phase=="playing" and z>1 and z<24 and not shown("meeting"))
				await shot("meaning-during")
			"inner-context","shell-context":
				check(tag+" prepared with givens only",course.paper.is_visible_in_tree() and shown("body") and not shown("intersection") and not shown("lesson_miter"))
			"inner-front-hits":
				await inspect_transfer(beat,tag,"lesson_hole_level_0","lesson_hole_front_dots")
			"inner-special":
				await inspect_transfer(beat,tag,"lesson_holeend_turn_v","lesson_holeend_front_dots")
			"shell-inner-height":
				await inspect_transfer(beat,tag,"lesson_inner_level_0","lesson_inner_front_dots")
		await finish()
		await input.frames(3)
		check(tag+" settles to authored state",course.player.state==course.player.after[i])
		check(tag+" caption fits and clears controls",course.stage.get_global_rect().encloses(course.caption.get_global_rect())
			and course.copy.get_content_height()<=course.copy.size.y+2
			and not course.caption.get_global_rect().intersects(course.space.view_controls.get_global_rect()))
		match tag:
			"inner-visible":
				check("inner draws both hidden curves after returning the material",shown("body") and not shown("cutaway")
					and shown("lesson_hole_curve_0") and shown("lesson_hole_curve_1") and not shown("lesson_miter"))
			"shell-inner-surfaces":
				check("switches to the small pair of curves without revealing inner answer",shown("cutaway") and shown("lesson_inner_top_ring")
					and shown("lesson_inner_side_ring") and shown("lesson_outer_curve") and not shown("lesson_inner_curve"))
			"shell-visible":
				check("shell shows visible outer and dashed inner after cleanup",shown("body") and shown("lesson_outer_curve")
					and shown("lesson_inner_curve") and not shown("cutaway") and not shown("lesson_miter"))
		if tag in captures:
			await shot(tag)
		if i<course.player.beats.size()-1:
			await input.key(KEY_D)
	check("lesson complete",course.player.phase=="complete")
	await input.click(course.progress.nodes[0])
	check("group jump restores opening",course.player.current==0 and not course.paper.is_visible_in_tree() and not shown("meeting"))
	await input.click(course.nav.get_node("CourseNav_lessons"))
	await input.frames(3)
	await input.click(course.nav.get_node("CourseNav_lessons"))
	for key in ["intersection-inner","intersection-shell"]:
		var entry: Button=course.task_grid.get_node("CourseTask_"+key)
		await input.click(entry)
		await input.frames(3)
		check(key+" original question still opens independently",course.active and course.current_task.id==key and course.player.current==0 and course.paper.is_visible_in_tree())
		await input.click(course.nav.get_node("CourseNav_lessons"))
		await input.frames(3)
	check("isolated no-focus window",root.save_path=="user://qa-intersection-walkthrough-"+suffix+".json"
		and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var file := FileAccess.open("res://qa/intersection-walkthrough-"+suffix+".json",FileAccess.WRITE)
	file.store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("INTERSECTION_WALKTHROUGH ",checks.size()," checks")
	root.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
