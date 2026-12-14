extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(label:String,passed:bool)->void:
	checks.append({"check":label,"passed":passed})
	if not passed:push_warning("COMBINATION_EXTRA "+label)

func shot(tag:String)->void:
	await h.frames(3);c.paper.queue_redraw();c.space.request_render();await RenderingServer.frame_post_draw
	var file:="combination-extra-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func finish()->void:
	for phase in ["typing","ready","playing"]:
		if c.player.phase==phase:await h.key(KEY_D)

func shown(key:String)->bool:
	return float(c.player.state.parts.get(key,{}).get("visibility",0))>.01

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("completion");await h.frames(5)
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	var entry:Button=c.task_grid.get_node_or_null("CourseTask_combination-third-2-45")
	check("new question in the completion chapter",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):
		report();return
	await h.click(entry);await h.frames(4)
	check("opens with a solid and drawing",c.active and c.paper.is_visible_in_tree() and c.space.is_visible_in_tree() and c.player.current==0)
	check("clean source image loads",load("res://"+c.current_task.source_image) is Texture2D)
	var scene:Dictionary=c.scenes[c.player.state.scene]
	var solution:Array=scene.entities.keys().filter(func(k):return k.begins_with("result_"))
	check("front and side givens only",shown("body") and shown("given_front_cap") and shown("given_side_dome") and not solution.any(shown) and not shown("miter"))
	var captures:Array=["given","tip-project","tip-place","plan-axis","meet","fit-square","miter","miter-extend","shaft-width","shaft-outline","flat-width","cone-section","cone-points","cone-curve","dome-width","dome-arcs","joins","clean"]
	for i in range(c.player.beats.size()):
		var beat:Dictionary=c.player.beats[i]
		var key:String=beat.id.get_slice(":",2)
		check(key+" order",c.player.current==i)
		if key in ["miter","miter-extend"]:
			await h.key(KEY_D)
			await h.key(KEY_D)
			await h.wait_seconds(float(beat.action.duration)*(.64 if key=="miter-extend" else .45))
			var stroke:String="miter_upper" if key=="miter-extend" else "miter"
			var fraction:float=c.player.state.parts[stroke].draw
			check(key+" pencil grows on fitted square",shown("miter_ruler") and c.player.phase=="playing" and fraction>0 and fraction<1)
			await shot(key+"-during")
		if key in ["cone-points","dome-width"]:
			var guides:Array=["cone_mid_0_v","cone_mid_0_h"] if key=="cone-points" else ["dome_max_0_v","dome_max_0_h"]
			var mark:="cone_mid_points" if key=="cone-points" else "dome_max_points"
			await h.key(KEY_D)
			check(key+" waits for input and points hidden",c.player.phase=="ready" and not shown(mark))
			await h.key(KEY_D)
			var crossing:Array=[]
			for f in beat.action.keyframes:
				if f.parts.has(guides[1]) and float(f.parts[guides[1]].visibility)==1.0:crossing.append(float(f.at))
			var target:float=(crossing[0]+crossing[1])*.5
			await h.wait_seconds(float(beat.action.duration)*target)
			var draw:=float(c.player.state.parts.get(guides[1],{}).get("draw",0))
			check(key+" projection draws before point",c.player.phase=="playing" and float(c.player.state.parts[guides[0]].draw)>.99 and draw>0 and draw<1 and not shown(mark))
			await shot(key+"-during")
			await h.wait_seconds(float(beat.action.duration))
			check(key+" creates point on settling",shown(mark) and c.player.phase=="settled")
		await finish();await h.frames(3)
		check(key+" stable",c.player.state==c.player.after[i])
		match key:
			"tip-project":check("projection before choosing the tip",shown("tip_drop") and not shown("plan_tip") and not shown("result_axis"))
			"tip-place":check("chosen tip before centerline",shown("plan_tip") and not shown("result_axis"))
			"plan-axis":check("centerline before transfer origin",shown("result_axis") and not shown("center_k"))
			"meet":check("intersection precedes square",shown("center_k") and shown("center_h") and shown("center_v") and not shown("miter_ruler"))
			"fit-square":check("square before ink",shown("miter_ruler") and not shown("miter"))
			"miter-extend":check("two directions ready for transfer",shown("miter") and shown("miter_upper") and not shown("miter_ruler"))
		check(key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key in captures:await shot(key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check("all projected curves visible at the end",c.player.phase=="complete" and solution.all(shown))
	check("all auxiliary lines removed",not scene.entities.keys().any(func(k):return not scene.entities[k].initial and k not in solution and shown(k)))
	check("hidden ring segments dashed",scene.entities.result_hidden_dome_join.paths.front[0].style=="dashed" and scene.entities.result_hidden_cone_join.paths.front[0].style=="dashed")
	await h.key(KEY_A);await finish()
	check("previous restores state before cleanup",shown("miter"))
	await h.click(c.progress.nodes[0]);await finish()
	check("jump to beginning restores givens",not solution.any(shown) and c.player.current==0)
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(37,12);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check("model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("exit returns to the task list",not c.active and entry.is_visible_in_tree())
	await h.click(entry);await h.frames(4)
	check("reopen displays only givens",c.player.current==0 and not solution.any(shown))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("isolated no-focus run",r.save_path=="user://qa-combination-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	report()

func report()->void:
	FileAccess.open("res://qa/combination-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("COMBINATION_EXTRA ",checks.size()," checks")
	r.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
