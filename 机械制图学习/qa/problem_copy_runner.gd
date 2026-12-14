extends RefCounted
var r
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]
func frames(n:=4)->void:await h.frames(n)
func check(name:String,ok:bool)->void:checks.append({"check":name,"passed":ok})
func problem(b:Dictionary)->bool:return b.get("kind",b.get("callout_kind",""))=="problem"
func question_button_exists(node:Node)->bool:
	if node is Button and node.text=="题":return true
	for child in node.get_children():
		if question_button_exists(child):return true
	return false
func capture(id:String,label,panel)->void:
	await frames(6);r.queue_redraw();await RenderingServer.frame_post_draw
	check(id+" no question button",not question_button_exists(r))
	check(id+" text fits",label.get_content_height()<=label.size.y+2)
	check(id+" panel fits",r.get_global_rect().encloses(panel.get_global_rect()))
	var file:String="problem-copy-"+id.replace(":","_")+"-"+suffix+".png"
	r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)
	pictures.append({"id":id,"file":file,"text":label.text})
func modern(id:String,kind:String,task_id:String)->void:
	r.course_host.enter(id,kind,task_id);await frames()
	var c=r.course_workspace
	for i in range(c.player.beats.size()):
		if not problem(c.player.beats[i]):continue
		c.player.current=i;c.player.prepare();await frames()
		await h.key(KEY_D);await frames()
		if c.player.phase=="playing":await h.key(KEY_D)
		await capture(id+"-"+c.player.beats[i].id,c.copy,c.caption)
	r.course_host.leave();await frames()
func legacy(id:String,kind:String,task_id:String)->void:
	print("PROBLEM_LEGACY ",id," ",kind," ",task_id)
	r.course_host.enter(id,kind,task_id);await frames()
	var d=r.course_host.controller()
	if id=="points" and kind=="question":
		d.current_beat=0;d.prepare_beat();await frames();await h.key(KEY_D)
		await capture("points-solution-entry",d.overlay.label,d.overlay.panel)
	for i in range(d.beats.size()):
		if not problem(d.beats[i]):continue
		d.current_beat=i
		if d.has_method("prepare_beat"):d.prepare_beat()
		else:d.prepare()
		await frames();await h.key(KEY_D);await frames()
		if d.phase=="playing":await h.key(KEY_D)
		if id=="plane" and d.beats[i].id in ["complete:problem","complete:parallel-context"]:
			await frames()
			check(d.beats[i].id+" four space vertices",d.spatial.names.filter(func(n):return n[0] in ["A","B","C","D"]).size()==4)
			check(d.beats[i].id+" missing projection hidden",not d.sheet.canvas.visible_refs.has("C_top"))
		await capture(id+"-"+d.beats[i].id,d.overlay.label,d.overlay.panel)
	r.course_host.leave();await frames()
func run(root,value:String)->void:
	r=root;suffix=value;h=load("res://line_practice_check.gd").new();h.r=r
	for id in r.course_workspace.registry.chapters:
		if "--only-line" in OS.get_cmdline_user_args() and id!="line":continue
		var chapter:Dictionary=r.course_workspace.registry.chapters[id]
		if id=="line" and "--skip-line" in OS.get_cmdline_user_args():continue
		print("PROBLEM_COPY ",suffix," ",id)
		r.open_map_example(id);await frames()
		if chapter.legacy:
			await legacy(id,"concept","")
			if id=="points":
				await legacy(id,"question","");r.show_knowledge_map();continue
			var tasks:Array=r.line_workspace.config.tasks if id=="line" else r.plane_questions.config.tasks
			for task in tasks:await legacy(id,"question",task.id)
		else:
			await modern(id,"concept","")
			for task in r.course_workspace.course.tasks:await modern(id,"question",task.id)
		r.show_knowledge_map();await frames()
	check("isolated save",r.save_path=="user://qa-course-beginner.json")
	check("offscreen",DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var report_suffix:String=("line-" if "--only-line" in OS.get_cmdline_user_args() else "")+suffix
	FileAccess.open("res://qa/problem-copy-"+report_suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
