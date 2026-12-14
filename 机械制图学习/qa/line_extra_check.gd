extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(name:String,passed:bool)->void:
	checks.append({"check":name,"passed":passed})
	if not passed:push_warning("LINE_EXTRA "+name)

func shot(tag:String)->void:
	await h.frames(3)
	c.paper.queue_redraw();r.queue_redraw()
	await RenderingServer.frame_post_draw
	var file:="line-extra-"+tag+"-"+suffix+".png"
	r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)
	pictures.append(file)

func finish()->void:
	if c.player.phase=="typing":await h.key(KEY_D)
	if c.player.phase=="ready":await h.key(KEY_D)
	if c.player.phase=="playing":await h.key(KEY_D)

func visible_parts()->Array:
	return c.player.state.parts.keys().filter(func(k):return c.player.state.parts[k].visibility>0)

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("line");await h.frames(4)
	var camera:Dictionary=r.observer.get_state().duplicate(true)
	var menu=r.line_workspace
	await h.click(r.line_tabs.get_node("LineMode_lessons"));await h.frames(4)
	check("nine tasks",menu.is_visible_in_tree() and menu.lesson_buttons.size()==9)
	var entry:Button=menu.lesson_list.find_child("Lesson_line-frontal-2-6",true,false)
	entry.get_parent().get_parent().ensure_control_visible(entry)
	await h.frames(2)
	check("new entry fits",r.get_global_rect().encloses(entry.get_global_rect()))
	await shot("list")
	await h.click(entry);await h.frames(4)
	check("line task opens in shared player",c.active and not menu.visible and c.chapter.id=="line" and c.space.visible)
	check("only A given in entry",visible_parts()==["axes","given_align","given_front","given_top","plane_V","plane_W","plane_H","space_axes","space_a"])
	check("clean original can load",ResourceLoader.exists("res://"+c.current_task.source_image))
	var natural:=["front-up","top-drop","side-vertical","side-b","side-down"]
	var stable_shots:=["given","front-up","top-result","turn","side-a","side-result","top-shared","finish"]
	for i in range(c.player.beats.size()):
		var b:Dictionary=c.player.beats[i]
		var key:String=b.id.trim_prefix("line-frontal-2-6:")
		check(key+" in order",c.player.current==i)
		await h.key(KEY_D)
		if key in natural:
			check(key+" waits to draw",c.player.phase=="ready")
			await h.key(KEY_D);await h.wait_seconds(float(b.action.duration)*.46)
			check(key+" draws naturally",c.player.phase=="playing" and c.player.state!=c.player.before[i] and c.player.state!=c.player.after[i])
			if key=="side-vertical":
				var draw:float=c.player.state.parts.side_vertical.draw
				check("vertical grows from turn before side points",draw>0 and draw<1 and not "a_side" in visible_parts())
			await shot(key+"-during")
			await h.wait_seconds(float(b.action.duration)*.62)
			check(key+" finishes naturally",c.player.phase=="settled")
		await finish();await h.frames(3)
		check(key+" stable",c.player.state==c.player.after[i])
		check(key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key in stable_shots:await shot(key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check("all 15 beats complete",c.player.phase=="complete" and c.player.beats.size()==15)
	check("two solutions plus shared top view",["front_up","front_down","side_up","side_down","top_result","both_top","space_up","space_down"].all(func(k):return k in visible_parts()))
	check("all construction guides clear",["reference","angle_up","angle_down","miter","depth","side_vertical","side_extension","a_level","b_level","c_level","b_drop","c_drop"].all(func(k):return not k in visible_parts()))
	await h.key(KEY_A);await finish()
	check("A steps back",c.current_beat.id.ends_with(":side-down"))
	await h.click(c.progress.nodes[2]);await finish()
	check("side section jump restores earlier construction",c.current_beat.id.ends_with(":turn") and not "space_down" in visible_parts())
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(30,10);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check("3D model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(3)
	check("exit returns to line task list",not c.active and not c.visible and menu.is_visible_in_tree())
	check("observation camera kept",r.observer.get_state()==camera)
	await h.click(entry);await h.frames(3)
	check("reentry starts at A",c.player.current==0 and not "space_up" in visible_parts())
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(3)
	await h.click(menu.lesson_buttons[0]);await h.frames(3)
	check("existing line task still opens",r.line_solution.active and not c.active)
	r.line_solution.exit();await h.frames(3)
	check("existing task still returns",menu.is_visible_in_tree())
	check("isolated offscreen run",r.save_path=="user://qa-line-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	FileAccess.open("res://qa/line-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("LINE_EXTRA ",checks.size()," checks")
	r.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
