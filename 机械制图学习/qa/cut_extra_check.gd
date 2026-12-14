extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(label:String,passed:bool)->void:
	checks.append({"check":label,"passed":passed})
	if not passed:push_warning("CUT_EXTRA "+label)

func shot(tag:String)->void:
	await h.frames(3);c.paper.queue_redraw();await RenderingServer.frame_post_draw
	var file:="cut-extra-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func finish()->void:
	for phase in ["typing","ready","playing"]:
		if c.player.phase==phase:await h.key(KEY_D)

func shown(key:String)->bool:
	return float(c.player.state.parts.get(key,{}).get("visibility",0))>.01

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("intersection_plane");await h.frames(5)
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	var entry:Button=c.task_grid.get_node_or_null("CourseTask_cut-prism-2-30")
	check("new task appears in chapter list",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):
		write_report();return
	await h.click(entry);await h.frames(4)
	check("opens in dual view with shape and paper",c.active and c.paper.is_visible_in_tree() and c.space.is_visible_in_tree() and c.player.current==0)
	check("redrawn source loads",load("res://"+c.current_task.source_image) is Texture2D)
	var scene:Dictionary=c.scenes[c.player.state.scene]
	var result:Array=scene.entities.keys().filter(func(k):return k.begins_with("side_"))
	check("only printed views and solid at entry",shown("body") and shown("front_outline") and shown("top_outline") and shown("top_joint") and not result.any(shown) and not shown("miter"))
	var natural:Dictionary={"frame-miter":["miter","bound_l_h",.36],"lower-joint":["joint_1_h","dots_joint",.52]}
	for i in range(c.player.beats.size()):
		var beat:Dictionary=c.player.beats[i]
		var key:String=beat.id.get_slice(":",1)+"-"+beat.id.get_slice(":",2)
		check(key+" order",c.player.current==i)
		if natural.has(key):
			var trace:Array=natural[key]
			await h.key(KEY_D)
			check(key+" awaits drawing",c.player.phase=="ready" and not shown(trace[0]))
			await h.key(KEY_D);await h.wait_seconds(float(beat.action.duration)*trace[2])
			var draw:=float(c.player.state.parts.get(trace[0],{}).get("draw",0))
			check(key+" partial stroke, no later line or mark",c.player.phase=="playing" and 0<draw and draw<1 and not shown(trace[1]))
			await shot(key+"-during")
			await h.wait_seconds(float(beat.action.duration))
			check(key+" finishes naturally",c.player.phase=="settled")
		await finish();await h.frames(3)
		check(key+" stable",c.player.state==c.player.after[i])
		check(key+" copy fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key in ["frame-given","frame-width","upper-outer","upper-peak-height","upper-roof","lower-joint","lower-short-edges","lower-clean"]:await shot(key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check("thirteen visible segments and central hidden segment",c.player.phase=="complete" and result.size()==14 and result.all(shown) and scene.entities.side_far_ridge.paths.front[0].style=="dashed")
	check("no layout guides on final drawing",not scene.entities.keys().any(func(k):return not scene.entities[k].initial and k not in result and shown(k)))
	await h.key(KEY_A);await finish()
	check("previous restores guides before final erasing",shown("miter") and shown("side_far_ridge"))
	await h.click(c.progress.nodes[1]);await finish()
	check("jump restores earlier outline state",shown("side_top") and shown("dots_outer") and not shown("side_roof_0") and not shown("side_floor"))
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(37,12);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check("model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("exit returns to chapter tasks",not c.active and entry.is_visible_in_tree())
	await h.click(entry);await h.frames(4)
	check("reopens from givens",c.player.current==0 and not result.any(shown) and not shown("miter"))
	await h.click(c.nav.get_node("CourseNav_lessons"))
	check("isolated non-focusing run",r.save_path=="user://qa-cut-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	write_report()

func write_report()->void:
	FileAccess.open("res://qa/cut-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("CUT_EXTRA ",checks.size()," checks")
	r.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
