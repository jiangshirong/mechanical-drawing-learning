extends RefCounted

var qa
var c
var r
var h

func capture(tag:String)->void:
	await qa.frames(3)
	r.queue_redraw()
	await RenderingServer.frame_post_draw
	var file="navigation-"+tag+"-"+qa.suffix+".png"
	qa.check(tag+" screenshot",r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	qa.pictures.append(file)

func check_migration()->void:
	var states={
		"course:combination":{"concept_step_id":"combination:bracket:visibility","question_task_id":"book-5-2-1","observation_id":"bracket","observations":{"bracket":{"yaw":0.88},"slope":{"yaw":0.51}}},
		"course:section":{"concept_step_id":"section:half:context"},
		"course:removed_section":{"concept_step_id":"removed_section:hole:context","observation_id":"hole","observation":{"yaw":0.22}},
		"course:gears":{"concept_step_id":"gears:pair:context"},
		"course:bearings":{"concept_step_id":"bearings:assembly:context","question_task_id":"bearing-assembly"},
		"course:dimensions":{"concept_step_id":"dimensions:location:context"},
		"course:requirements":{"concept_step_id":"requirements:shaft:context"},
		"course:roughness":{"concept_step_id":"roughness:quality:context"}}
	var migration=preload("res://course_migration.gd")
	migration.migrate(states,c.registry)
	qa.check("valid migrated data",r.valid_observation_save({"schema_version":1,"states":states}))
	qa.check("split state",states["course:combination"].observations.slope.yaw==0.51 and states["course:completion"].observations.bracket.yaw==0.88 and states["course:completion"].concept_step_id=="combination:bracket:detail")
	qa.check("moved question",states["course:section"].question_task_id=="book-5-2-1")
	qa.check("merged observation",states["course:section"].observations.hole.yaw==0.22)
	qa.check("per-topic cursors",states["course:requirements"].topic_steps.size()==3 and states["course:gears"].topic_steps.size()==2 and states["course:section"].topic_steps.size()==2)
	var snapshot=states.duplicate(true)
	migration.migrate(states,c.registry)
	qa.check("migration idempotent",snapshot==states)
	r.states=states
	for key in ["requirements","gears","section","completion"]:
		r.open_map_example(key)
		await qa.frames()
		c.start_concept()
		await qa.frames()
		qa.check(key+" restores cursor",c.current_beat.id==snapshot["course:"+key].concept_step_id)
		for i in range(c.topic_picker.item_count):
			var topic=c.course.topics[c.topic_picker.get_item_id(i)]
			var start=c.course.concept.groups[topic.first]
			var target=snapshot["course:"+key].topic_steps.get(start.id,start.beats[0].id)
			c.topic_picker.item_selected.emit(i)
			await qa.frames()
			qa.check(key+" "+topic.title+" restore",c.current_beat.id==target and c.topic_picker.selected==i)
		c.navigate("map")
		await qa.frames()
	for alias in ["removed_section","dimensions","bearings","roughness","bracket"]:
		r.open_map_example(alias)
		await qa.frames()
		qa.check(alias+" alias",c.chapter.id==c.registry.aliases[alias].chapter and c.observation_id==c.registry.aliases[alias].group)
		c.navigate("map")
		await qa.frames()
	r.course_host.enter("combination","question","book-5-2-1")
	qa.check("old task link",c.active and c.chapter.id=="section" and c.current_task.id=="book-5-2-1")
	c.navigate("map")
	r.save_states()
	var persisted=JSON.parse_string(FileAccess.get_file_as_string(r.save_path))
	qa.check("isolated save round trip",r.valid_observation_save(persisted) and persisted.states["course:requirements"].topic_steps.size()>=3)

func run(runner)->void:
	qa=runner;c=qa.c;r=qa.r;h=qa.h
	var map=r.knowledge_map
	qa.check("isolated window",r.save_path=="user://qa-navigation-"+qa.suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	qa.check("map groups and cards",map.graph.groups.size()==5 and map.buttons.size()==13)
	map.view.fit_content()
	await capture("map")
	qa.check("labels use native font scale",is_equal_approx(map.buttons.points.get_node("Text").get_global_transform().get_scale().x,1.0))
	var card=map.buttons.completion
	map.view.zoom_at(map.view.zoom*1.12,card.get_global_rect().get_center()-map.view.global_position)
	await qa.frames()
	qa.check("zoom tracks labels",is_equal_approx(map.buttons.completion.get_node("Text").get_global_transform().get_scale().x,1.0))
	map.view.fit_content()
	await qa.frames()
	for node in map.graph.nodes:
		var key=node.id
		var button=map.buttons[key]
		qa.check(key+" in viewport",map.view.get_global_rect().encloses(button.get_global_rect()))
		qa.check(key+" title only",map.buttons[key].get_child_count()==1 and map.buttons[key].get_node("Text").text==node.title)
		await h.click_at(button.get_global_rect().get_center())
		await qa.frames()
		qa.check(key+" opens",not r.map_active and (r.data.id==key if c.registry.chapters[key].legacy else c.visible and c.chapter.id==key))
		if c.registry.chapters[key].legacy:
			r.show_knowledge_map()
			await qa.frames()
			continue
		qa.check(key+" actual counts",c.course.tasks.size()==int(node.tasks) and c.course.concept.groups.size()==int(node.sections))
		for b in c.scene_tabs.get_children():qa.check(key+" "+str(b.name)+" thumbnail",b.icon!=null)
		await h.click(c.nav.get_node("CourseNav_lessons"))
		await qa.frames()
		if key in c.registry.reorganized:
			qa.check(key+" filters fit",r.get_global_rect().encloses(c.filters.get_global_rect()))
			for i in range(c.course.topics.size()):
				var topic=c.course.topics[i]
				await h.click(c.filters.get_child(i+1))
				await qa.frames()
				for t in c.course.tasks:
					qa.check(t.id+" "+topic.title,c.task_grid.get_node("CourseTask_"+t.id).visible==(t.id in topic.tasks))
				if key=="completion" and i==1 or key in ["requirements","section"] and i==0:await capture(key+"-list")
				var last=c.task_grid.get_node("CourseTask_"+topic.tasks[-1])
				await h.click(last)
				await qa.frames()
				qa.check(key+" filtered entry "+topic.title,c.active and c.current_task.id==topic.tasks[-1])
				await h.click(c.nav.get_node("CourseNav_lessons"))
				await qa.frames()
				qa.check("return "+topic.title,c.filters.get_child(i+1).button_pressed and last.is_visible_in_tree())
			await h.click(c.filters.get_child(0))
			qa.check(key+" reset",c.task_grid.get_children().all(func(b):return b.visible))
		await h.click(c.nav.get_node("CourseNav_concept"))
		await qa.frames()
		qa.check(key+" footer",r.get_global_rect().encloses(c.footer.get_global_rect()))
		for i in range(c.course.concept.groups.size()):
			var g=c.course.concept.groups[i]
			await h.click(c.progress.nodes[i])
			await qa.frames(2)
			qa.check(key+" "+g.id+" jump",c.active and c.current_beat.id==g.beats[0].id and c.scene_id==g.scene)
			if g.id in ["structure","key","roughness_meaning","bracket","missing","shaft"]:
				await qa.settle()
				await capture(key+"-"+g.id)
		await h.click(c.nav.get_node("CourseNav_map"))
		await qa.frames()
		qa.check(key+" current",r.map_active and map.current_example==key and map.buttons[key].get_meta("visual_state")=="current")
	await capture("return")
	await check_migration()
	FileAccess.open("res://qa/navigation-"+qa.suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":qa.checks,"pictures":qa.pictures},"\t"))
