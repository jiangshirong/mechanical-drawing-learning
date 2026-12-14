extends RefCounted

var checks: Array = []

func check(label: String, passed: bool) -> void:
	checks.append({"check":label,"passed":passed})

func run(root, input, suffix: String) -> void:
	var course = root.course_workspace
	if "--open-chapters" in OS.get_cmdline_user_args():
		var graph = root.knowledge_map
		var nodes = graph.graph.nodes.duplicate()
		nodes.reverse()
		for pass_id in range(2):
			for item in nodes:
				if pass_id == 0:
					root.states.clear()
					graph.mark_current("")
				await input.frames(3)
				var card = graph.buttons[item.id]
				check(item.id+" enabled",not card.disabled)
				await input.click_at(card.get_global_rect().get_center())
				await input.frames(3)
				var id = item.example
				check(id+" direct entry",not root.map_active and (root.data.id==id if course.registry.chapters[id].legacy else course.visible and course.chapter.id==id))
				root.show_knowledge_map()
		print("OPEN CHAPTERS ",checks.size()," checks; failed ",checks.filter(func(c):return not c.passed))
		return
	if "--map-titles" in OS.get_cmdline_user_args():
		var graph = root.knowledge_map
		graph.mark_current("plane")
		await input.frames(4)
		await capture(root,"map",suffix)
		for zoom in [1.0, 1.25]:
			graph.view.zoom_at(graph.view.zoom * zoom,graph.view.size / 2)
			await input.frames(3)
			for item in graph.graph.nodes:
				var card = graph.buttons[item.id]
				var title = card.get_node("Text")
				check(item.id+" title",card.get_child_count()==1 and title.text==item.title)
				check(item.id+" centered",title.get_global_rect().get_center().distance_to(card.get_global_rect().get_center())<1.5)
		print("MAP TITLES ",checks.size()," checks; failed ",checks.filter(func(c):return not c.passed))
		return
	for id in course.registry.chapters:
		root.open_map_example(id)
		await input.frames(3)
		if course.registry.chapters[id].legacy:
			for key in ["front","left","top"]:
				var view:Button=root.free_shell.find_child("Camera_"+key,true,false)
				await input.click(view)
				check(id+" camera "+key,view.button_pressed and not root.observation_views.values().any(func(b):return b!=view and b.button_pressed))
			continue
		var nav := course.nav as Control
		var tabs := nav.get_node("CourseNav_observe").get_global_rect() as Rect2
		check(id+" lecture before tasks",tabs.end.x < nav.get_node("CourseNav_concept").global_position.x and nav.get_node("CourseNav_concept").global_position.x < nav.get_node("CourseNav_lessons").global_position.x)
		tabs=tabs.merge(nav.get_node("CourseNav_lessons").get_global_rect())
		check(id+" tabs centred",absf(tabs.get_center().x-root.size.x/2)<1)
		check(id+" map at right",tabs.end.x<nav.get_node("CourseNav_map").global_position.x)
		check(id+" strip below stage",course.stage.get_global_rect().end.y<=course.film.global_position.y)
		check(id+" strip fits window",root.get_global_rect().encloses(course.film.get_global_rect()))
		if id=="threads" and course.film_scroll.get_h_scroll_bar().visible:
			var event:=InputEventMouseButton.new()
			event.position=course.film_scroll.get_global_rect().get_center()
			event.button_index=MOUSE_BUTTON_WHEEL_DOWN
			event.pressed=true
			root.get_viewport().push_input(event,true)
			event=event.duplicate()
			event.pressed=false
			root.get_viewport().push_input(event,true)
			await input.frames(2)
			check("scroll through long object strip",course.film_scroll.scroll_horizontal>0)
		for item in course.course.observations:
			var button:Button=course.scene_tabs.get_node("Scene_"+item.id)
			await input.click(button)
			await input.frames(2)
			var tag:String=id+"/"+item.id
			check(tag+" object selected",button.button_pressed and course.observation_id==item.id and course.scene_id==item.state.scene)
			check(tag+" real thumbnail",button.icon!=null and button.icon.get_size()==Vector2(96,72))
			check(tag+" selected thumbnail reachable",course.film_scroll.get_global_rect().grow(1).encloses(button.get_global_rect()))
			check(tag+" observation stage below navigation",not course.title_block.visible and course.stage.global_position.y-nav.get_global_rect().end.y<=13)
			if course.scenes[course.scene_id].get("layout")=="paper":
				check(tag+" full width sheet",not course.space.is_visible_in_tree() and course.paper.size.x==course.stage.size.x)
			if id=="intersection_solids" and item.id=="inner":
				check(tag+" three projection controls",course.space.view_buttons.size()==3)
				await capture(root,"observe",suffix)
		await input.click(nav.get_node("CourseNav_lessons"))
		check(id+" chapter list",not course.film.is_visible_in_tree() and course.tasks.is_visible_in_tree() and course.title_block.get_node("TaskLegend").is_visible_in_tree())
		for task in course.task_grid.get_children():
			var source := "concept.svg" if task.text.left(1).is_valid_int() else "lessons.svg"
			check(id+" "+task.text, task.icon.resource_path.ends_with(source))
		if id in ["basic_solids","intersection_solids"]:await capture(root,"list-"+id,suffix)
		await input.click(nav.get_node("CourseNav_map"))
		check(id+" return to current chapter",root.map_active and root.knowledge_map.current_example==id)
	await capture(root,"map",suffix)
	var entry = root.knowledge_map.find_child("ShowUpdates",true,false)
	var panel = root.knowledge_map.get_node("Updates")
	check("hidden without confirmed update",not entry.visible)
	panel.latest = OssUpdate.current + 1
	panel.availability_changed.emit()
	await input.frames(2)
	await input.click(entry)
	await input.frames(3)
	var updates = root.knowledge_map.get_node("Updates")
	check("updates open",updates.visible)
	await capture(root,"updates",suffix)
	var update = updates.find_child("Update", true, false)
	check("update label and no download prompt",update.text=="更新" and updates.status.text.is_empty())
	await input.click(update)
	check("development build isolated", updates.visible and updates.status.text=="开发版未配置发行基线")
	await input.click(updates.close_button)
	check("updates closed",not updates.visible and root.map_active)
	var report:=FileAccess.open("res://qa/showcase-"+suffix+".json",FileAccess.WRITE)
	report.store_string(JSON.stringify(checks,"\t"))
	print("SHOWCASE ",checks.size()," checks; failed ",checks.filter(func(c):return not c.passed).size())

func capture(root, page:String, suffix:String)->void:
	root.queue_redraw()
	await RenderingServer.frame_post_draw
	root.get_viewport().get_texture().get_image().save_png("res://qa/showcase-"+page+"-"+suffix+".png")
