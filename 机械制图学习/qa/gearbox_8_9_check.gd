extends RefCounted

func run(qa) -> void:
	var c=qa.c
	var h=qa.h
	qa.check("isolated save",qa.r.save_path=="user://qa-gearbox-8-9-%s.json"%qa.suffix and DisplayServer.window_get_position().x<0)
	qa.r.open_map_example("part_drawing")
	await qa.frames()
	await h.click(c.nav.get_node("CourseNav_lessons"))
	var entry:Button=c.task_grid.get_node("CourseTask_read-gearbox-8-9")
	await h.click(entry)
	qa.check("opens from questions",c.active and c.mode=="question" and not c.model_column.visible)
	qa.check("source drawing loads",load("res://"+c.current_task.source_image) is Texture2D)
	var shown:=func(key):return c.player.state.parts.get(key,{}).get("visibility",0)>.01
	for i in range(c.player.beats.size()):
		var b:Dictionary=c.current_beat
		var key:String=b.id.get_slice(":",2)
		qa.check(b.id+" in order",c.player.current==i)
		if key=="port":
			if c.player.phase=="typing":await h.key(KEY_D)
			qa.check("port waits for input",c.player.phase=="ready" and not shown.call("d_bore"))
			await h.click(c.next)
			await h.wait_seconds(float(b.action.duration)*.29)
			qa.check("guides precede the bore",c.player.phase=="playing" and shown.call("center_height") and not shown.call("d_bore"))
			await qa.shot(b.id,"during")
		await qa.settle()
		await qa.frames(2)
		qa.check(b.id+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key in ["question","title","k","m5position","direction","solid","port","final"]:await qa.shot(b.id,"settled")
		if key=="solid":
			await h.click(c.space.view_buttons[2])
			qa.check("top view is available during construction",c.space.view_buttons[2].button_pressed and c.player.current==i)
			await h.click(c.space.view_buttons[0])
			qa.check("front matches D direction",c.space.view_buttons[0].button_pressed and is_zero_approx(c.space.yaw) and is_zero_approx(c.space.pitch))
		if i+1<c.player.beats.size():await h.key(KEY_D)
	qa.check("D complete",c.player.phase=="complete" and c.model_column.visible and shown.call("d_bore") and shown.call("d_far") and shown.call("d_screw3") and shown.call("d_lower_4") and not shown.call("center_height"))
	await h.click(c.nav.get_node("CourseNav_lessons"))
	qa.check("back to list",not c.active and c.tasks.is_visible_in_tree())
	await h.click(entry)
	qa.check("reopens at full drawing",c.player.current==0 and shown.call("figure") and not shown.call("d_bore"))
	FileAccess.open("res://qa/gearbox-8-9-"+qa.suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":qa.checks,"pictures":qa.pictures},"\t"))
