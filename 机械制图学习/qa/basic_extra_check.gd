extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(label:String,passed:bool)->void:
	checks.append({"check":label,"passed":passed})
	if not passed:push_warning("BASIC_EXTRA "+label)

func shot(tag:String)->void:
	await h.frames(3);c.paper.queue_redraw();await RenderingServer.frame_post_draw
	var file:="basic-extra-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func finish()->void:
	if c.player.phase=="typing":await h.key(KEY_D)
	if c.player.phase=="ready":await h.key(KEY_D)
	if c.player.phase=="playing":await h.key(KEY_D)

func shown(key:String)->bool:
	return float(c.player.state.parts.get(key,{}).get("visibility",0))>.01

func walk(number:int,natural:Dictionary,stable:Array)->void:
	var prefix:=str(number)
	var entry:Button=c.task_grid.get_node_or_null("CourseTask_basic-surface-2-"+prefix)
	check(prefix+" entry registered",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):return
	await h.click(entry);await h.frames(4)
	check(prefix+" opens fresh in dual view",c.active and c.space.is_visible_in_tree() and c.paper.is_visible_in_tree() and c.player.current==0 and c.player.phase=="typing")
	check(prefix+" clean source loads",load("res://"+c.current_task.source_image) is Texture2D)
	var scene:Dictionary=c.scenes[c.player.state.scene]
	var known:Array=[];var answers:Array=[]
	for p in ["A","B","C"]:
		for v in ["front","top","side"]:
			if v==scene.parameters.given[p]:known.append(p+"_"+v)
			else:answers.append(p+"_"+v)
		answers.append(p+"_space")
	check(prefix+" initial givens only",known.all(shown) and not answers.any(shown) and shown("body"))
	check(prefix+" transfer line is not given",not shown("miter") and not shown("miter_extension"))
	for i in range(c.player.beats.size()):
		var b:Dictionary=c.player.beats[i]
		var key:String=b.id.get_slice(":",1)+"-"+b.id.get_slice(":",2)
		check(prefix+" "+key+" order",c.player.current==i)
		if key=="A-miter-draw":
			if number==26:
				check(prefix+" corner guides drawn before joining front corner",shown("miter_datum_h") and shown("miter_datum_v") and shown("miter_origin") and not shown("miter") and not scene.entities.has("miter_equal_h"))
			else:
				check(prefix+" two construction points precede 45 degrees",shown("miter_origin") and shown("miter_second") and not shown("miter"))
			if number==26:
				await h.key(KEY_D);await h.key(KEY_D);await h.wait_seconds(.34)
				var diagonal:Dictionary=c.player.state.parts.get("miter",{})
				check(prefix+" 45 degree line grows naturally",c.player.phase=="playing" and float(diagonal.get("draw",0))>0 and float(diagonal.get("draw",1))<1 and not shown("A_depth"))
				await shot(prefix+"-"+key+"-during")
		if key.ends_with("-transfer-depth") or (number==27 and key in ["B-circle-hit","C-circle-hit"]):
			check(prefix+" "+key+" reuses the drawn line",shown("miter") and shown("miter_extension") and not b.action.parts.has("miter"))
		if natural.has(key):
			await h.key(KEY_D)
			check(prefix+" "+key+" waits to draw",c.player.phase=="ready")
			await h.key(KEY_D);await h.wait_seconds(float(b.action.duration)*float(natural[key][2]))
			var stroke:Dictionary=c.player.state.parts.get(natural[key][0],{})
			check(prefix+" "+key+" partial stroke before marking point",c.player.phase=="playing" and float(stroke.get("draw",0))>0 and float(stroke.get("draw",1))<1 and not shown(natural[key][1]))
			await shot(prefix+"-"+key+"-during")
			await h.wait_seconds(float(b.action.duration)*.88)
			check(prefix+" "+key+" settles naturally",c.player.phase=="settled" and shown(natural[key][1]))
		await finish();await h.frames(3)
		check(prefix+" "+key+" stable",c.player.state==c.player.after[i])
		check(prefix+" "+key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key in stable:await shot(prefix+"-"+key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check(prefix+" completed",c.player.phase=="complete" and known.all(shown) and answers.all(shown))
	check(prefix+" guides cleared",not scene.entities.keys().any(func(key):return not scene.entities[key].initial and key not in answers and shown(key)))
	await h.key(KEY_A);await finish()
	check(prefix+" previous works",c.player.current==c.player.beats.size()-2)
	await h.click(c.progress.nodes[0]);await finish()
	check(prefix+" first section restores givens",c.player.current==0 and known.all(shown) and not answers.any(shown))
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(30,10);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check(prefix+" model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check(prefix+" exits to chapter tasks",not c.active and entry.is_visible_in_tree())
	await h.click(entry);await h.frames(4)
	check(prefix+" reopens at givens",c.player.current==0 and known.all(shown) and not answers.any(shown))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("basic_solids");await h.frames(5)
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("existing tasks retained",c.task_grid.get_child_count()==8)
	await walk(26,{"B-on-face":["B_up","B_front",.56]},["A-given","A-on-edge","A-miter-datum","A-miter-draw","A-transfer-depth","B-on-face","C-clean"])
	await walk(27,{"C-circle-hit":["C_across","C_top",.54]},["A-given","A-choose","B-choose","C-clean"])
	await walk(28,{"A-on-generator":["A_a_align","A_front",.56]},["A-given","A-generator-base","A-on-generator","C-clean"])
	await walk(29,{"A-circle-hit":["A_drop","A_candidate_0",.33]},["A-given","A-section-radius","A-circle-hit","A-choose","C-clean"])
	check("isolated offscreen run",r.save_path=="user://qa-basic-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	FileAccess.open("res://qa/basic-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("BASIC_EXTRA ",checks.size()," checks")
	r.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
