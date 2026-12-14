extends RefCounted

var root
var input
var suffix: String
var checks: Array = []
var timings: Array = []
var pictures: Array = []
var window: Array

func check(label: String, ok: bool) -> void:
	checks.append({"check": label, "passed": ok})

func window_state() -> Array:
	return [DisplayServer.window_get_mode(), DisplayServer.window_get_size(), DisplayServer.window_get_position()]

func visible_button(parent: Node, title: String) -> Button:
	for button in parent.find_children("*", "Button", true, false):
		if button.is_visible_in_tree() and button.text == title:
			return button
	return null

func framing() -> Array:
	var player = root.course_host.controller()
	if player == root.line_demo:
		return [player.paper.offset, player.paper.zoom, player.space.camera.transform]
	if player in [root.points_demo, root.line_solution, root.plane_demo, root.plane_solution]:
		return [player.sheet.view.pan, player.sheet.view.zoom] if player.sheet.visible else []
	if root.course_workspace.active:
		var c = root.course_workspace
		return [c.stage.size, c.space.size, c.paper.size, c.space.camera.transform]
	return []

func capture(tag: String) -> Image:
	var path := "res://qa/lesson-switch-" + tag + "-" + suffix + ".png"
	var image: Image = root.get_viewport().get_texture().get_image()
	image.save_png(path)
	pictures.append(path)
	return image

func click_transition(button: Button, tag: String, entering: bool, take_picture: bool) -> void:
	await input.reveal(button)
	await input.frames(1)
	var position := button.get_global_rect().get_center()
	var event := InputEventMouseButton.new()
	event.position = position
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = true
	root.get_viewport().push_input(event, true)
	event = event.duplicate()
	event.pressed = false
	var start := Time.get_ticks_usec()
	root.get_viewport().push_input(event, true)
	var handler_ms := (Time.get_ticks_usec() - start) / 1000.0
	root.queue_redraw()
	await RenderingServer.frame_post_draw
	var drawn_ms := (Time.get_ticks_usec() - start) / 1000.0
	timings.append({"route": tag, "handler_ms": handler_ms, "first_frame_ms": drawn_ms})
	check(tag + " first frame", root.presentation_active() == entering and window_state() == window)
	var first := framing()
	var initial_image: Image
	if take_picture: initial_image = capture(tag + "-first")
	await input.frames(3)
	root.queue_redraw()
	await RenderingServer.frame_post_draw
	check(tag + " stable framing", first == framing())
	if take_picture:
		var settled_image := capture(tag + "-settled")
		# These opening beats hold the drawing still while their caption types.
		if entering:
			var copy: Control = root.course_workspace.copy if root.course_workspace.active else root.line_demo.copy
			var text_area := Rect2i(copy.get_global_rect()).grow(2)
			initial_image.fill_rect(text_area, Color.BLACK)
			settled_image.fill_rect(text_area, Color.BLACK)
		check(tag + " first drawing matches settled pixels", initial_image.get_data() == settled_image.get_data())

func round_trip(parent: Node, button: Button, tag: String, pictures_needed := false) -> void:
	check(tag + " entry visible", button != null and button.is_visible_in_tree())
	if not button: return
	var bounds := {}
	for title in ["知识图谱","观察","题目","讲解"]:
		bounds[title]=visible_button(parent,title).get_global_rect()
	var return_title: String="题目" if visible_button(parent,"题目").button_pressed else "观察"
	await click_transition(button, tag + "-in", true, pictures_needed)
	for title in bounds:
		var tab:=visible_button(root,title)
		check(tag+" stable header "+title,tab!=null and tab.get_global_rect()==bounds[title])
	check(tag+" no footer exit",visible_button(root,"退出")==null)
	var current:=visible_button(root,"讲解" if button.text=="讲解" else "题目")
	check(tag+" active tab", current!=null and current.button_pressed)
	var leave := visible_button(root,return_title)
	if not leave: return
	await click_transition(leave, tag + "-out", false, pictures_needed)
	check(tag + " returned", parent.is_visible_in_tree() and button.is_visible_in_tree())

func rapid_reentry(course) -> void:
	course.observe()
	course.space.yaw = .92
	course.space.update_camera()
	course.start_concept()
	course.player.jump(course.course.concept.groups.size() - 1)
	var player = course.player
	while (not player.has_action() or player.prepares_with_text()) and player.current + 1 < player.beats.size():
		player.current += 1
		player.prepare()
	var target: String = player.beats[player.current].id
	player.complete_busy()
	if player.phase == "ready": player.advance()
	check("exit during action", player.phase == "playing")
	course.exit_lesson()
	check("observation restored immediately", not course.active and is_equal_approx(course.space.yaw, .92))
	course.start_concept()
	check("resume before first draw", course.active and player.beats[player.current].id == target and player.state == player.before[player.current])
	course.exit_lesson()
	await input.frames(5)
	check("cancelled action stays closed", not course.active and player.phase == "idle" and window == window_state())

func cross_navigation(task:Button, tag:String)->void:
	await input.click(task)
	await input.click(visible_button(root,"讲解"))
	var player=root.course_host.controller()
	var concept:=visible_button(root,"讲解")
	check(tag+" question to concept",player!=null and concept.button_pressed)
	if player==null:return
	await input.key(KEY_D)
	var phase:String=player.phase
	await input.click(concept)
	check(tag+" current concept keeps playback",player.phase==phase and concept.button_pressed)
	await input.click(visible_button(root,"题目"))
	check(tag+" concept to list",not root.presentation_active() and task.is_visible_in_tree())
	await input.click(task)
	await input.click(visible_button(root,"知识图谱"))
	check(tag+" question to map",root.map_active and not root.presentation_active())

func run(main, helper, size_name: String) -> void:
	root = main
	input = helper
	suffix = size_name
	window = window_state()
	check("isolated offscreen run", root.save_path == "user://qa-lesson-switch-" + suffix + ".json" and window[2].x < 0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var course = root.course_workspace
	for id in course.registry.chapters:
		root.open_map_example(id)
		await input.frames(3)
		var page: Control = root.free_shell if course.registry.chapters[id].legacy else course
		await round_trip(page, visible_button(page, "讲解"), id, id in ["line", "intersection_solids"])
		if id in ["points", "line", "plane", "intersection_solids"]:
			await input.click(visible_button(page, "题目"))
			var list_page: Control = {"points":root.chapter_lessons, "line":root.line_workspace, "plane":root.plane_questions}.get(id, course)
			await round_trip(list_page, visible_button(list_page, "讲解"), id + "-list")
			var tasks: Array
			match id:
				"points": tasks = root.chapter_lessons.buttons
				"line": tasks = root.line_workspace.lesson_buttons
				"plane": tasks = root.plane_questions.lesson_buttons
				_: tasks = course.task_grid.get_children()
			var task: Button = tasks[-1] if id == "intersection_solids" else tasks[0]
			await round_trip(list_page, task, id + "-question", id == "intersection_solids")
			await round_trip(list_page, task, id + "-repeat")
			if id in ["points","line","plane"]:
				await round_trip(list_page,tasks[-1],id+"-supplement")
			if id == "intersection_solids": await rapid_reentry(course)
			if id == "intersection_solids": course.show_tasks()
			await cross_navigation(tasks[-1],id)
		root.show_knowledge_map()
		await input.frames(2)
	# The older full-section guide can still be opened from its observation controller.
	root.open_map_example("points")
	for i in range(root.catalog.size()):
		if root.catalog[i].id == "section": root.load_example(i, false); break
	root.guide.enter()
	root.guide.go_to(1)
	root.guide.exit()
	root.guide_step_id = ""
	root.guide.enter()
	await input.frames(4)
	check("legacy guide cancels pending camera motion", root.guide.active and root.guide.current_step == 0 and root.guide.animation == null)
	root.guide.exit()
	check("legacy guide restores observation in same window", root.free_shell.visible and window == window_state())
	var report := {"checks":checks, "timings":timings, "pictures":pictures}
	FileAccess.open("res://qa/lesson-switch-" + suffix + ".json", FileAccess.WRITE).store_string(JSON.stringify(report, "\t"))
