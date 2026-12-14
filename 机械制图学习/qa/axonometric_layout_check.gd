extends RefCounted

func shown(c, id: String) -> bool:
	return c.player.state.parts.get(id, {}).get("visibility", c.paper.scene.entities[id].initial) > .01

func run(qa) -> void:
	var c = qa.c
	var h = qa.h
	var r = qa.r
	qa.check("isolated and offscreen", r.save_path == "user://qa-axonometric-layout-%s.json" % qa.suffix and DisplayServer.window_get_position().x < 0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	r.open_map_example("combination")
	await qa.frames()
	await h.click(c.nav.get_node("CourseNav_concept"))
	qa.check("exercises absent from concept navigation",c.course.concept.groups.all(func(g):return not g.id.begins_with("axonometric-")))
	await h.click(c.nav.get_node("CourseNav_lessons"))
	for part in [2, 3]:
		var entry: Button=c.task_grid.get_node("CourseTask_axonometric-%d" % part)
		await h.click(entry)
		var prefix := "combination:axonometric-%d:" % part
		var group_beats: Array = c.current_task.lesson.groups[0].beats
		var scene: Dictionary = c.paper.scene
		var outlines: Array = scene.entities.keys().filter(func(k): return "_solid_" in k or "_dashed_" in k)
		qa.check(prefix+"begins from the supplied drawing", c.current_beat.id == prefix+"reference" and shown(c,"reference") and c.model_column.visible and outlines.all(func(k):return not shown(c,k)))
		for b in group_beats:
			var key: String = b.id.get_slice(":",2)
			qa.check(b.id+" order", c.current_beat.id == b.id and c.mode=="question" and c.progress.current == 0)
			if key == "depth":
				if c.player.phase == "typing": await h.key(KEY_D)
				qa.check(b.id+" ready", c.player.phase=="ready" and not shown(c,"side_limits"))
				await h.click(c.next)
				await h.wait_seconds(float(b.action.duration)*.16)
				qa.check(b.id+" horizontal precedes vertical and result", c.player.phase=="playing" and shown(c,"depth_0_h") and not shown(c,"depth_0_v") and not shown(c,"side_limits"))
				await qa.shot(b.id,"during")
			await qa.settle()
			await qa.frames(2)
			qa.check(b.id+" settled", c.player.state==c.player.after[c.player.current])
			qa.check(b.id+" readable caption", c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
			if key in ["reference","direction","layout","look-down","look-left","origin","depth","finish"] or (part==2 and key=="plan-slot") or (part==3 and key=="mounts"):
				await qa.shot(b.id,"settled")
			if key=="layout":
				var boxes: Dictionary={}
				for view in ["front","top","side"]:
					var points: Array=scene.entities["layout_"+view].paths.front[0].points
					boxes[view]=Rect2(c.paper.at(points[0],"front"),Vector2.ZERO).expand(c.paper.at(points[2],"front"))
				qa.check(b.id+" sheet alignment", is_equal_approx(boxes.front.position.x,boxes.top.position.x) and is_equal_approx(boxes.front.end.x,boxes.top.end.x) and is_equal_approx(boxes.front.position.y,boxes.side.position.y) and is_equal_approx(boxes.front.end.y,boxes.side.end.y) and is_equal_approx(boxes.top.size.y,boxes.side.size.x))
				qa.check(b.id+" room for each view",boxes.front.end.x<boxes.side.position.x and boxes.front.end.y<boxes.top.position.y and outlines.all(func(k):return not shown(c,k)))
			if key=="direction": qa.check(b.id+" front", is_zero_approx(c.space.yaw) and is_zero_approx(c.space.pitch))
			if key=="look-down": qa.check(b.id+" overhead", c.model_column.visible and is_equal_approx(c.space.pitch,PI/2))
			if key=="look-left": qa.check(b.id+" left", c.model_column.visible and is_equal_approx(c.space.yaw,-PI/2) and is_zero_approx(c.space.pitch))
			if key=="origin": qa.check(b.id+" only datum", not shown(c,"reference") and shown(c,"datum") and outlines.all(func(k):return not shown(c,k)))
			if key=="turn":
				var m: Array=scene.entities.diagonal_0.paths.front[0].points
				var delta: Vector2=c.paper.at(m[1],"front")-c.paper.at(m[0],"front")
				qa.check(b.id+" 45 degrees on paper", delta.x>0 and is_equal_approx(delta.x,delta.y))
			if key=="depth":
				for i in [0,1]:
					var a: Array=scene.entities["depth_%d_h"%i].paths.front[0].points
					var v: Array=scene.entities["depth_%d_v"%i].paths.front[0].points
					qa.check(b.id+" continuous turn "+str(i),a[1]==v[0] and a[0][1]==a[1][1] and v[0][0]==v[1][0] and v[1][1]<v[0][1])
			if key=="finish":
				qa.check(b.id+" final lines only", outlines.all(func(k):return shown(c,k)) and not shown(c,"diagonal_0") and not shown(c,"side_limits") and not shown(c,"reference"))
			else: await h.key(KEY_D)
		await h.click(c.nav.get_node("CourseNav_lessons"))
		qa.check(prefix+"returns to questions",not c.active and c.tasks.is_visible_in_tree())
	await h.click(c.task_grid.get_node("CourseTask_axonometric-2"))
	qa.check("can replay initial model and drawing",shown(c,"reference") and c.current_beat.id=="combination:axonometric-2:reference")
	FileAccess.open("res://qa/axonometric-layout-"+qa.suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":qa.checks,"pictures":qa.pictures},"\t"))
