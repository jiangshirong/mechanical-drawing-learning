extends RefCounted

func run(qa) -> void:
	var c=qa.c
	var h=qa.h
	qa.check("isolated offscreen",qa.r.save_path=="user://qa-third-4-2-%s.json"%qa.suffix and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	qa.r.open_map_example("completion")
	await qa.frames()
	await h.click(c.nav.get_node("CourseNav_lessons"))
	qa.check("selected exercises only",not c.task_grid.has_node("CourseTask_combination-4-2-4"))
	for part in [1,2,3]:
		var id="combination-4-2-"+str(part)
		var entry=c.task_grid.get_node("CourseTask_"+id)
		await h.click(entry)
		var scene:Dictionary=c.paper.scene
		var shown:=func(key):return c.player.state.parts.get(key,{}).get("visibility",scene.entities[key].initial)>.01
		var result:Array=scene.entities.keys().filter(func(k):return k.begins_with("result_"))
		qa.check(id+" starts with givens",c.active and c.mode=="question" and c.model_column.visible and c.paper_column.visible and shown.call("given_front") and result.all(func(k):return not shown.call(k)))
		qa.check(id+" clean image",load("res://"+c.current_task.source_image) is Texture2D)
		if part==3:qa.check("existing plan border",shown.call("given_frame"))
		for i in range(c.player.beats.size()):
			var b=c.current_beat
			var key:String=b.id.get_slice(":",2)
			qa.check(b.id+" order",c.player.current==i)
			if key in ["mouth","broad","toe"]:
				if c.player.phase=="typing":await h.key(KEY_D)
				qa.check(b.id+" waits",c.player.phase=="ready")
				await h.click(c.next)
				await h.wait_seconds(float(b.action.duration)*.28)
				qa.check(b.id+" projects before result",c.player.phase=="playing" and c.player.state!=c.player.before[i] and c.player.state!=c.player.after[i])
				await qa.shot(b.id,"during")
			await qa.settle()
			await qa.frames(2)
			qa.check(b.id+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
			if key in ["given","clean","frame","slope","floor"]:await qa.shot(b.id,"settled")
			if i+1<c.player.beats.size():await h.key(KEY_D)
		qa.check(id+" complete",c.player.phase=="complete" and result.all(shown))
		for k in scene.entities:
			if not k.begins_with("result_") and not scene.entities[k].initial:
				qa.check(id+" construction cleared "+k,not shown.call(k))
		await h.click(c.nav.get_node("CourseNav_lessons"))
		qa.check(id+" back to questions",not c.active and c.tasks.is_visible_in_tree())
		await h.click(entry)
		qa.check(id+" replays from start",c.player.current==0 and result.all(func(k):return not shown.call(k)))
		await h.click(c.nav.get_node("CourseNav_lessons"))
	FileAccess.open("res://qa/third-4-2-"+qa.suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":qa.checks,"pictures":qa.pictures},"\t"))
