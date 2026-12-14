extends SceneTree

var failures: Array[String] = []
var window_tag: String

func _initialize() -> void:
	run.call_deferred()

func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		push_error(message)

func capture(tag: String) -> void:
	await process_frame
	await process_frame
	RenderingServer.force_draw()
	check(root.get_texture().get_image().save_png("res://qa/third-4-1-"+window_tag+"-"+tag+".png")==OK, tag+" capture")

func run() -> void:
	window_tag = "minimum" if "--minimum" in OS.get_cmdline_user_args() else "normal"
	root.size = Vector2i(1060,720) if window_tag=="minimum" else Vector2i(1440,900)
	var app = load("res://main.tscn").instantiate()
	root.add_child(app)
	OS.low_processor_usage_mode = false
	await process_frame
	app.open_map_example("combination")
	var c = app.course_workspace
	c.nav.get_node("CourseNav_lessons").pressed.emit()
	check(c.task_grid.get_node_or_null("CourseTask_combination-4-1-4")==null,"part selection")
	for n in [1,2,3]:
		var id = "combination-4-1-"+str(n)
		var b = c.task_grid.get_node("CourseTask_"+id)
		b.pressed.emit()
		print("checking ",id)
		await process_frame
		var p = c.player
		var entities = c.scenes[c.scene_id].entities
		check(p.active and p.current==0 and c.space.is_visible_in_tree() and c.paper.is_visible_in_tree(),id+" open")
		check(load("res://"+c.current_task.source_image) is Texture2D,id+" source")
		for key in entities:
			if key.begins_with("result_"):
				check(p.state.parts.get(key,{}).get("visibility",0)==0,id+" initial "+key)
		for i in range(p.beats.size()):
			check(p.current==i,id+" order "+str(i))
			if p.phase=="typing": p.advance()
			if p.phase=="ready": p.advance()
			if p.beats[i].id.ends_with(":bounds"):
				await create_timer(.55).timeout
				check(p.phase=="playing",id+" animated transfer")
				await capture(str(n)+"-during")
			if p.phase=="playing": p.advance()
			await process_frame
			await process_frame
			check(c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2,id+" caption "+str(i))
			if i==0: await capture(str(n)+"-start")
			if i<p.beats.size()-1: p.advance()
		check(p.phase=="complete",id+" complete")
		for key in entities:
			var should_show = entities[key].initial or key.begins_with("result_")
			check((p.state.parts.get(key,{}).get("visibility",0)>.99)==bool(should_show),id+" final "+key)
		await capture(str(n)+"-final")
		c.nav.get_node("CourseNav_lessons").pressed.emit()
		check(not c.active and c.tasks.visible,id+" return to list")
		b.pressed.emit()
		check(c.active and p.current==0,id+" reopen")
		c.nav.get_node("CourseNav_lessons").pressed.emit()
	print("4-1 ",window_tag," failures=",failures.size())
	quit(0 if failures.is_empty() else 1)
