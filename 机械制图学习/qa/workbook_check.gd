extends RefCounted

func run(qa) -> void:
	var c=qa.c
	var h=qa.h
	var r=qa.r
	qa.check("isolated offscreen",r.save_path=="user://qa-workbook-%s.json"%qa.suffix and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var cases:Array=JSON.parse_string(FileAccess.get_file_as_string("res://qa/workbook-cases.json"))
	var chapter=""
	for row in cases:
		var id:String=row.id
		if chapter!=row.chapter:
			if chapter!="":r.show_knowledge_map();await qa.frames()
			chapter=row.chapter
			r.open_map_example(chapter)
			await qa.frames()
			if chapter=="line":await h.click(r.line_tabs.get_node("LineMode_lessons"))
			elif chapter=="plane":await h.click(r.plane_tabs.get_node("PlaneMode_lessons"))
			else:await h.click(c.nav.get_node("CourseNav_lessons"))
			await qa.frames()
		var button:Button
		if chapter=="line":button=r.line_workspace.lesson_list.find_child("Lesson_"+id,true,false)
		elif chapter=="plane":button=r.plane_questions.find_child("PlaneLesson_"+id,true,false)
		else:button=c.task_grid.get_node("CourseTask_"+id)
		var scroll=button.get_parent().get_parent()
		if scroll is ScrollContainer:scroll.ensure_control_visible(button)
		await qa.frames(2)
		qa.check(id+" reachable",button.is_visible_in_tree() and r.get_global_rect().encloses(button.get_global_rect()))
		await h.click(button)
		qa.check(id+" launched",c.active and c.current_task.id==id and c.player.beats.size()==int(row.beats))
		qa.check(id+" image",load("res://"+c.current_task.source_image) is Texture2D)
		for i in range(c.player.beats.size()):
			var b=c.current_beat
			qa.check(b.id+" step",c.player.current==i)
			if id in ["book-2-32","book-4-9-4","book-6-8"] and i==3:
				if c.player.phase=="typing":await h.key(KEY_D)
				if c.player.phase=="ready":await h.click(c.next)
				await h.wait_seconds(float(b.action.duration)*.32)
				qa.check(id+" drawing",c.player.phase=="playing" and c.player.state!=c.player.after[i])
				await qa.shot(id,"during")
			await qa.settle()
			await qa.frames(2)
			qa.check(b.id+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
			if i==0 or i==c.player.beats.size()-1 or id in ["book-7-3","book-7-1-2"]:await qa.shot(id,str(i))
			if i+1<c.player.beats.size():await h.key(KEY_D)
		qa.check(id+" complete",c.player.phase=="complete")
		await h.click(c.nav.get_node("CourseNav_lessons"))
		qa.check(id+" back",not c.active)
		print("WORKBOOK ",id)
	FileAccess.open("res://qa/workbook-"+qa.suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":qa.checks,"pictures":qa.pictures},"\t"))
