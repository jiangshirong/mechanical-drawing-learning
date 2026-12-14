extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(label:String,passed:bool)->void:
	checks.append({"check":label,"passed":passed})
	if not passed:push_warning("PLANE_EXTRA "+label)

func shot(tag:String)->void:
	await h.frames(3)
	c.paper.queue_redraw();r.queue_redraw()
	await RenderingServer.frame_post_draw
	var file:="plane-extra-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func finish()->void:
	if c.player.phase=="typing":await h.key(KEY_D)
	if c.player.phase=="ready":await h.key(KEY_D)
	if c.player.phase=="playing":await h.key(KEY_D)

func shown(key:String)->bool:
	return float(c.player.state.parts.get(key,{}).get("visibility",0))>0

func walk(menu,index:int,slug:String,expected:int,known:Array,answers:Array,natural:Dictionary,stable:Array)->void:
	var entry:Button=menu.lesson_buttons[index]
	await h.click(entry);await h.frames(4)
	check(slug+" opens with dual view",c.active and c.space.is_visible_in_tree() and c.paper.is_visible_in_tree() and not menu.visible and c.chapter.id=="plane")
	check(slug+" clean source loads",load("res://"+c.current_task.source_image) is Texture2D)
	check(slug+" known drawing only",known.all(shown) and not answers.any(shown))
	check(slug+" starts before construction",c.player.current==0 and c.player.phase=="typing" and not c.player.has_action())
	for i in range(c.player.beats.size()):
		var b:Dictionary=c.player.beats[i]
		var key:String=b.id.get_slice(":",1)
		check(slug+" "+key+" in order",c.player.current==i)
		await h.key(KEY_D)
		if natural.has(key):
			check(slug+" "+key+" waits to draw",c.player.phase=="ready")
			await h.key(KEY_D);await h.wait_seconds(float(b.action.duration)*float(natural[key][2]))
			var stroke:Dictionary=c.player.state.parts.get(natural[key][0],{})
			check(slug+" "+key+" draws line before marking point",c.player.phase=="playing" and float(stroke.get("draw",0))>0 and float(stroke.get("draw",1))<1 and not shown(natural[key][1]))
			await shot(slug+"-"+key+"-during")
			await h.wait_seconds(float(b.action.duration)*.9)
			check(slug+" "+key+" settles",c.player.phase=="settled")
		await finish();await h.frames(3)
		check(slug+" "+key+" stable",c.player.state==c.player.after[i])
		check(slug+" "+key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key in stable:await shot(slug+"-"+key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check(slug+" completes in "+str(expected)+" beats",c.player.phase=="complete" and c.player.beats.size()==expected)
	check(slug+" answers retained",known.all(shown) and answers.all(shown))
	var visible:Array=c.player.state.parts.keys().filter(func(id):return shown(id))
	var allowed:Array=known+answers
	check(slug+" all guides removed",visible.size()==allowed.size() and visible.all(func(id):return id in allowed))
	await h.key(KEY_A);await finish()
	check(slug+" previous works",c.player.current==expected-2)
	await h.click(c.progress.nodes[0]);await finish()
	check(slug+" section jump restores givens",c.player.current==0 and not answers.any(shown))
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(30,10);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check(slug+" model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check(slug+" exits to plane tasks",not c.active and not c.visible and menu.is_visible_in_tree())
	await h.click(entry);await h.frames(4)
	check(slug+" reopens at givens",c.player.current==0 and known.all(shown) and not answers.any(shown))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("plane");await h.frames(5)
	var camera:Dictionary=r.observer.get_state().duplicate(true)
	await h.click(r.plane_tabs.get_node("PlaneMode_lessons"));await h.frames(4)
	var menu=r.plane_questions
	check("eleven tasks",menu.is_visible_in_tree() and menu.lesson_buttons.size()==11)
	for button in menu.lesson_buttons:
		button.get_parent().get_parent().ensure_control_visible(button)
		await h.frames(2)
		check("entry fits: "+str(button.name),r.get_global_rect().encloses(button.get_global_rect()))
	await shot("list")
	var common:=["axis","given_align_A","given_align_B","given_align_C","given_front_AB","given_front_BC","given_front_A","given_front_B","given_front_C","given_top_AB","given_top_BC","given_top_A","given_top_B","given_top_C","space_surface","space_edges","space_A","space_B","space_C"]
	await walk(menu,8,"2-11",13,common+["given_front_AE","given_front_E","given_top_CD","given_top_D"],
		["d_v","e_h","cd_v","de_v","de_h","ea_h","space_D","space_E"],
		{"d-point":["d_align","d_v",.22],"n-transfer":["n_transfer","n_h",.49]},
		["given","d-front-parallel","d-point","e-parallel","e-top-parallel","join-top"])
	await walk(menu,9,"2-12",8,common,["k_v","k_h","space_K"],
		{"height-line":["z_level","m_v",.48],"depth-line":["y_level","k_h",.48],"k-project":["k_transfer","k_v",.22]},
		["given","height-line","join-mn","depth-line","k-project","finish"])
	check("observation camera preserved",r.observer.get_state()==camera)
	await h.click(menu.lesson_buttons[0]);await h.frames(4)
	check("old plane task still opens",r.plane_solution.active and not c.active)
	r.plane_solution.exit();await h.frames(4)
	check("old task still returns",menu.is_visible_in_tree())
	check("isolated offscreen run",r.save_path=="user://qa-plane-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	FileAccess.open("res://qa/plane-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("PLANE_EXTRA ",checks.size()," checks")
	r.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
