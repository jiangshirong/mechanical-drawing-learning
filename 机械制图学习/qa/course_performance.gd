extends RefCounted

const State = preload("res://course_state.gd")

func frame_times(count: int, samples: Array[float], step: Callable = Callable()) -> void:
	var previous := Time.get_ticks_usec()
	for i in range(count):
		if step.is_valid():
			step.call()
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		samples.append((now - previous) / 1000.0)
		previous = now

func timing_stats(samples: Array[float]) -> Dictionary:
	var sorted := samples.duplicate()
	sorted.sort()
	return {"frames": sorted.size(), "median_ms": sorted[sorted.size() / 2], "p95_ms": sorted[ceili(sorted.size() * .95) - 1]}

func run(root, input, suffix: String) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var stage := "before" if "--before" in OS.get_cmdline_user_args() else "after"
	var c = root.course_workspace
	root.open_map_example("intersection_plane")
	await input.click(c.scene_tabs.get_node("Scene_sphere"))
	await input.frames(8)
	var before_orbit: PackedByteArray = c.space.viewport.get_texture().get_image().get_data()
	var initial_yaw: float = c.space.yaw
	var point: Vector2 = c.space.get_global_rect().get_center()
	var button := InputEventMouseButton.new()
	button.button_index = MOUSE_BUTTON_LEFT
	button.position = point
	button.pressed = true
	root.get_viewport().push_input(button, true)
	var rotate := func():
		var motion := InputEventMouseMotion.new()
		motion.position = point
		motion.relative = Vector2(1, .15)
		motion.button_mask = MOUSE_BUTTON_MASK_LEFT
		root.get_viewport().push_input(motion, true)
	var rotation_samples: Array[float] = []
	await frame_times(60, rotation_samples, rotate)
	var rotation := timing_stats(rotation_samples)
	var rotation_awake := not OS.low_processor_usage_mode
	var after_orbit: PackedByteArray = c.space.viewport.get_texture().get_image().get_data()
	button = button.duplicate()
	button.pressed = false
	root.get_viewport().push_input(button, true)
	if not is_equal_approx(c.space.yaw, initial_yaw - 60 * .008) or before_orbit == after_orbit:
		push_error("Performance probe did not rotate the model")
		return

	root.states["course:intersection_plane"]["concept_step_id"] = "intersection_plane:prism:land-depth"
	await input.click(c.nav.get_node("CourseNav_concept"))
	await input.key(KEY_D)
	if c.player.phase != "ready":
		push_error("Performance probe did not reach the construction step")
		return
	var index: int = c.player.current
	var started := Time.get_ticks_usec()
	for i in range(12):
		c.layout_copy()
	var caption_ms := (Time.get_ticks_usec() - started) / 12000.0
	started = Time.get_ticks_usec()
	for i in range(300):
		State.sample(c.player.before[index], c.player.after[index], c.player.routes[index], (i + .5) / 300.0)
	var sample_ms := (Time.get_ticks_usec() - started) / 300000.0

	await input.click(c.next)
	if c.player.phase != "playing":
		push_error("Performance probe did not start the animation")
		return
	await input.frames(3)
	# UPDATE_ONCE expires in the renderer but its property keeps the last request.
	# Reset that property here so an unnecessary new request is observable.
	if stage == "after" and c.space.viewport.render_target_update_mode == SubViewport.UPDATE_ONCE:
		c.space.viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	var drawing_samples: Array[float] = []
	await frame_times(60, drawing_samples)
	var drawing := timing_stats(drawing_samples)
	var drawing_awake := not OS.low_processor_usage_mode
	var space_idle: bool = c.space.viewport.render_target_update_mode == SubViewport.UPDATE_DISABLED
	var advanced: bool = c.player.state != c.player.before[index]
	var deadline := Time.get_ticks_msec() + 20000
	started = Time.get_ticks_usec()
	while c.player.phase == "playing" and Time.get_ticks_msec() < deadline:
		await RenderingServer.frame_post_draw
		var now := Time.get_ticks_usec()
		drawing_samples.append((now - started) / 1000.0)
		started = now
	if not advanced or c.player.state != c.player.after[index] or c.player.phase != "settled":
		push_error("Performance probe did not finish the construction")
		return
	if c.copy.get_content_height() > c.copy.size.y + 2:
		push_error("Performance probe caption does not fit")
		return
	await input.frames(3)
	c.paper.queue_redraw()
	await RenderingServer.frame_post_draw
	if stage == "after" and not (space_idle and rotation_awake and drawing_awake and OS.low_processor_usage_mode):
		push_error("Unexpected render modes: 3D idle %s, rotation awake %s, drawing awake %s, settled idle %s" %
			[space_idle, rotation_awake, drawing_awake, OS.low_processor_usage_mode])
		return
	root.get_viewport().get_texture().get_image().save_png("res://qa/performance-" + stage + "-" + suffix + ".png")
	if root.save_path != "user://qa-course-beginner.json" or DisplayServer.window_get_position().x >= 0 or not DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS):
		push_error("Performance probe must run offscreen with an isolated save")
		return
	var report := {"rotation": rotation, "drawing": drawing, "full_drawing": timing_stats(drawing_samples), "caption_ms": caption_ms, "pose_sample_ms": sample_ms,
		"adapter": RenderingServer.get_video_adapter_name(), "size": str(root.get_viewport().get_visible_rect().size)}
	FileAccess.open("res://qa/performance-" + stage + "-" + suffix + ".json", FileAccess.WRITE).store_string(JSON.stringify(report, "\t"))
