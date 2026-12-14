extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(name:String,ok:bool)->void:
	checks.append({"check":name,"passed":ok})
	if not ok:push_warning("POINTS_EXTRA "+name)

func shot(tag:String)->void:
	await h.frames(3)
	c.paper.queue_redraw()
	r.queue_redraw()
	await RenderingServer.frame_post_draw
	var file:="points-extra-"+tag+"-"+suffix+".png"
	r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)
	pictures.append({"file":file,"beat":c.current_beat.id,"text":c.copy.text})

func finish()->void:
	if c.player.phase=="typing":await h.key(KEY_D)
	if c.player.phase=="ready":await h.key(KEY_D)
	if c.player.phase=="playing":await h.key(KEY_D)

func has_question_button(node:Node)->bool:
	if node is Button and node.text=="题":return true
	for child in node.get_children():
		if has_question_button(child):return true
	return false

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("points");await h.frames(4)
	var camera:Dictionary=r.observer.get_state().duplicate(true)
	var document:Dictionary=r.practice.document.duplicate(true)
	var selection:Array=r.practice.selection.duplicate(true)
	await h.click(r.points_tabs.get_node("Mode_lessons"));await h.frames(3)
	var menu=r.chapter_lessons
	check("two actual point tasks",menu.is_visible_in_tree() and menu.buttons.size()==2)
	check("both entries fit",menu.buttons.all(func(b):return r.get_global_rect().encloses(b.get_global_rect())))
	var entry:Button=menu.column.get_node("Lesson_points-two-views-2-2")
	await h.click(entry);await h.frames(4)
	check("new task opens through list",c.active and c.current_task.id=="points-two-views-2-2" and not menu.visible)
	check("only printed projections given",["A","B","C","D"].all(func(p):return c.player.state.parts["answer_"+p].visibility==0 and c.player.state.parts["space_"+p].visibility==0))
	check("all eight known projections visible",["A_front","A_side","B_front","B_top","C_front","C_side","D_top","D_side"].all(func(p):return c.player.state.parts["given_"+p].visibility==1))
	var natural:=["a-turn","a-rays","c-turn","d-align","axon-a-1","axon-b-1","axon-c-1","axon-d-0"]
	for i in range(c.player.beats.size()):
		var b:Dictionary=c.player.beats[i]
		var key:String=b.id.trim_prefix("points-two-views-2-2:")
		check(key+" ordered",c.player.current==i)
		await h.key(KEY_D)
		if key in natural:
			check(key+" waits for D",c.player.phase=="ready")
			await h.key(KEY_D);await h.wait_seconds(float(b.action.duration)*.45)
			check(key+" natural intermediate",c.player.phase=="playing" and c.player.state!=c.player.before[i] and c.player.state!=c.player.after[i])
			if key=="a-rays":
				check("space point waits for its projection rays",c.player.state.parts.rays_A.draw>0 and c.player.state.parts.space_A.visibility==0)
			await shot(key+"-during")
			if key=="c-turn" or key=="d-align" or key.begins_with("axon-"):
				await h.wait_seconds(float(b.action.duration)*.3)
				await shot(key+"-second-line")
				await h.wait_seconds(float(b.action.duration)*.3+.1)
			else:await h.wait_seconds(float(b.action.duration)*.6+.1)
			check(key+" natural completion",c.player.phase=="settled" and c.player.state==c.player.after[i])
		await finish();await h.frames(3)
		check(key+" correct stable state",c.player.state==c.player.after[i])
		if b.text.contains("Y_H") or b.text.contains("Y_W"):
			check(key+" copy renders both subscript letters",c.copy.get_parsed_text()==b.text.replace("Y_H","YH").replace("Y_W","YW"))
			for note in c.paper.scene.entities.axes.labels:
				if note.text not in ["Y_H","Y_W"]:continue
				var origin:Vector2=c.paper.global_position+c.paper.at(note.at,"front")
				var glyph_box:=Rect2(origin+Vector2(4,-30),Vector2(36,34))
				check(key+" caption clears "+note.text,not glyph_box.intersects(c.caption.get_global_rect()))
		check(key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		check(key+" no question button",not has_question_button(c))
		if key.ends_with("-answer") or key in ["given","d-clean","axon-start","complete"] or (key.begins_with("axon-") and key.length()==6):
			await shot(key)
		if key=="d-answer":
			var p:Array=c.paper.scene.entities.answer_D.dots.front[0]
			check("d prime coincides with O",is_zero_approx(p[0]) and is_zero_approx(p[1]))
		if key=="given":
			check("problem card has no excess height",c.caption.size.y<=c.copy.get_content_height()+80)
		if key=="axon-start":
			check("both drawings remain available for transfer",not c.space.visible and c.paper.view_rects.size()==2 and c.player.state.parts.reference_answer_A.visibility==1)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check("finishes all 38 beats",c.player.phase=="complete" and c.player.beats.size()==38)
	check("four axonometric points visible",["A","B","C","D"].all(func(p):return c.player.state.parts["axon_"+p].visibility==1))
	check("construction lines removed",c.player.state.parts.keys().filter(func(k):return k.begins_with("route_") or k.begins_with("measure_")).all(func(k):return c.player.state.parts[k].visibility==0))
	await h.key(KEY_A);await finish()
	check("back restores prior beat",c.player.current==c.player.beats.size()-2)
	await h.click(c.progress.nodes[1]);await finish()
	check("group jump restores B",c.current_beat.id=="points-two-views-2-2:b-known" and c.space.visible)
	var yaw:float=c.space.yaw
	var centre:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=centre;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=centre;move.relative=Vector2(30,10);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true);await h.frames(2)
	check("model rotates during lesson",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("exit returns to point list",not c.active and not c.visible and menu.is_visible_in_tree())
	check("original point work preserved",r.observer.get_state()==camera and r.practice.document==document and r.practice.selection==selection)
	await h.click(entry);await h.frames(3)
	check("reentry starts from clean givens",c.player.current==0 and c.player.state.parts.answer_A.visibility==0)
	await h.key(KEY_D);await h.key(KEY_D);await h.key(KEY_D)
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.wait_seconds(.2)
	check("exit cancels pending callbacks",not c.active and c.player.phase=="idle" and menu.visible)
	await h.click(menu.buttons[0]);await h.frames(3)
	check("original task still opens",r.points_demo.active and r.points_demo.kind=="solution" and not c.active)
	r.points_demo.exit();await h.frames(3)
	check("original task returns to same list",menu.is_visible_in_tree())
	check("isolated offscreen run",r.save_path=="user://qa-course-beginner.json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	FileAccess.open("res://qa/points-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
