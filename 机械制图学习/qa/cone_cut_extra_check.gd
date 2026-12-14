extends RefCounted

var r
var c
var h
var suffix:String
var checks:Array=[]
var pictures:Array=[]

func check(label:String,passed:bool)->void:
	checks.append({"check":label,"passed":passed})
	if not passed:push_warning("CONE_CUT_EXTRA "+label)

func shot(tag:String)->void:
	await h.frames(3);c.paper.queue_redraw();c.space.request_render();await RenderingServer.frame_post_draw
	var file:="cone-cut-extra-"+tag+"-"+suffix+".png"
	check(tag+" screenshot saved",r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)==OK)
	pictures.append(file)

func finish()->void:
	for phase in ["typing","ready","playing"]:
		if c.player.phase==phase:await h.key(KEY_D)

func shown(key:String)->bool:
	return float(c.player.state.parts.get(key,{}).get("visibility",0))>.01

func walk(number:int)->void:
	var prefix:=str(number)
	var entry:Button=c.task_grid.get_node_or_null("CourseTask_cut-cone-2-"+prefix)
	check(prefix+" entry in chapter tasks",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):return
	await h.click(entry);await h.frames(4)
	check(prefix+" starts with visible model and drawing",c.active and c.paper.is_visible_in_tree() and c.space.is_visible_in_tree() and c.player.current==0)
	check(prefix+" clean source image loads",load("res://"+c.current_task.source_image) is Texture2D)
	var scene:Dictionary=c.scenes[c.player.state.scene]
	var solution:Array=scene.entities.keys().filter(func(k):return k.begins_with("result_"))
	check(prefix+" known only at start",shown("body") and shown("original_circle") and shown("side_axis") and not solution.any(shown) and not shown("miter"))
	var captures:Array=["frame-given","curve-sample-circle","curve-sample-side"]
	var outlines:Array=["preview_slope_edge","preview_shelf_edge","preview_vertical_edge"] if number==38 else []
	if number==38:
		captures.append_array(["frame-identify-slope","frame-identify-shelf","frame-identify-vertical","frame-meaning","top-shelf-pairs","top-shelf-edge","side-shelf-outline","curve-compare","curve-curve"])
	else:captures.append_array(["section-peak","section-bottom-side","curve-sample-top","curve-clean"])
	for i in range(c.player.beats.size()):
		var beat:Dictionary=c.player.beats[i]
		var key:String=beat.id.get_slice(":",1)+"-"+beat.id.get_slice(":",2)
		check(prefix+" "+key+" order",c.player.current==i)
		if key=="frame-local-cut":
			await h.key(KEY_D)
			check("38 starts cut with the intact cone and no answer",shown("uncut") and not shown("body") and not solution.any(shown))
			await h.key(KEY_D);await h.wait_seconds(float(beat.action.duration)*.75)
			check("38 removed material moves as an opaque piece",c.player.phase=="playing" and float(c.player.state.parts.discarded.visibility)==1.0 and float(c.player.state.parts.discarded.move[1])>26.0 and shown("body") and not shown("uncut"))
			await shot("38-local-cut-during")
		if key=="curve-sample-side":
			await h.key(KEY_D)
			check(prefix+" side transfer waits to start and dot is hidden",c.player.phase=="ready" and not shown("sample_side_points"))
			await h.key(KEY_D);await h.wait_seconds(float(beat.action.duration)*(.56 if number==38 else .42))
			var stroke:Dictionary=c.player.state.parts.get("sample_turn_0_v",{})
			check(prefix+" actual turning stroke grows before pair",c.player.phase=="playing" and float(stroke.get("draw",0))>0 and not shown("sample_side_points"))
			await shot(prefix+"-"+key+"-during")
			await h.wait_seconds(float(beat.action.duration))
			check(prefix+" pair appears at completed transfer",c.player.phase=="settled" and shown("sample_side_points"))
		await finish();await h.frames(3)
		check(prefix+" "+key+" settled geometry",c.player.state==c.player.after[i])
		check(prefix+" "+key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key.begins_with("frame-identify-"):
			var tag:=key.trim_prefix("frame-identify-")
			check("38 isolates only requested cut and boundary: "+tag,shown("preview_"+tag+"_face") and outlines.filter(shown)==["preview_"+tag+"_edge"] and not solution.any(shown))
		if key=="frame-meaning":
			check("38 distinguishes three yellow intersections and the two seams before drafting",outlines.all(shown) and shown("preview_seams") and not solution.any(shown))
		if key=="top-height-circle":
			check("38 reading highlights cleared before drawing points",not outlines.any(shown) and not shown("preview_seams") and shown("shelf_circle") and not solution.any(shown))
		if key=="curve-compare":
			check("38 compares the constructed point with the chord before drawing the answer",shown("sample_side_points") and shown("compare_chord") and shown("compare_detail_point") and not shown("sample_circle") and not shown("miter") and not shown("result_side_vertical_1"))
			var rect:Array=scene.entities.compare_card.patch_rect
			var left:Vector2=c.paper.global_position+c.paper.at(rect.slice(0,2),"front")
			var right:Vector2=c.paper.global_position+c.paper.at([rect[0]+rect[2],rect[1]+rect[3]],"front")
			var magnified:=Rect2(left,right-left)
			check("38 enlarged comparison fits the paper and is not covered by the caption",c.paper.get_global_rect().encloses(magnified) and not c.caption.get_global_rect().intersects(magnified))
		if key in captures:await shot(prefix+"-"+key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check(prefix+" complete authored drawing",solution.all(shown) and c.player.phase=="complete")
	check(prefix+" removed silhouette and guides cleared",not scene.entities.keys().any(func(k):return (k.begins_with("original_") or (not scene.entities[k].initial and k not in solution and k not in outlines)) and shown(k)))
	if number==38:
		check("38 final repeats only the three cut boundaries",outlines.all(shown) and not shown("preview_seams"))
		check("38 upper chord is dashed in the top view",scene.entities.result_top_hidden_chord.paths.front[0].style=="dashed")
	else:
		check("39 visible curve is a solid stroke",scene.entities.result_side_vertical_curve.paths.front[0].style=="solid")
	await h.key(KEY_A);await finish()
	check(prefix+" previous restores original outline before cleanup",shown("original_circle"))
	await h.click(c.progress.nodes[0]);await finish()
	check(prefix+" jump restores givens",not solution.any(shown) and c.player.current==0)
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(37,12);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check(prefix+" model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check(prefix+" exit to tasks",not c.active and entry.is_visible_in_tree())
	await h.click(entry);await h.frames(4)
	check(prefix+" reopens with givens only",c.player.current==0 and not solution.any(shown))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)

func walk_notch()->void:
	var entry:Button=c.task_grid.get_node_or_null("CourseTask_cut-cone-2-41")
	check("41 entry in chapter tasks",is_instance_valid(entry) and entry.is_visible_in_tree())
	if not is_instance_valid(entry):return
	await h.click(entry);await h.frames(4)
	check("41 starts with model and drawing",c.active and c.paper.is_visible_in_tree() and c.space.is_visible_in_tree() and c.player.current==0)
	check("41 clean source image loads",load("res://"+c.current_task.source_image) is Texture2D)
	var scene:Dictionary=c.scenes[c.player.state.scene]
	var solution:Array=scene.entities.keys().filter(func(k):return k.begins_with("result_"))
	check("41 starts with givens only",shown("body") and shown("given_cut_front") and shown("given_base_circle") and shown("side_axis") and not shown("miter") and not solution.any(shown))
	var captures:Array=["given","identify-shelf","identify-slope","identify-seam","shelf-points","shelf-arc","hidden-seam","peak","axis-cross","top-slope","side-outline","clean"]
	for i in range(c.player.beats.size()):
		var beat:Dictionary=c.player.beats[i]
		var key:String=beat.id.get_slice(":",2)
		check("41 "+key+" order",c.player.current==i)
		if key=="remove":
			await h.key(KEY_D)
			check("41 starts removal with full cone",shown("uncut") and not shown("body"))
			await h.key(KEY_D);await h.wait_seconds(float(beat.action.duration)*.74)
			check("41 corner removed as one solid",c.player.phase=="playing" and shown("discarded") and shown("body") and not shown("uncut") and float(c.player.state.parts.discarded.move[0])<-32.0)
			await shot("41-remove-during")
		if key=="middle-transfer":
			await h.key(KEY_D)
			check("41 transfer starts without side dots",c.player.phase=="ready" and shown("mid_low_top_points") and not shown("mid_low_side_points"))
			await h.key(KEY_D)
			var vertical_times:Array=[]
			for frame in beat.action.keyframes:
				var part:Dictionary=frame.parts.get("mid_low_turn_0_v",{})
				if float(part.get("visibility",0))==1:vertical_times.append(float(frame.at))
			var halfway:float=(vertical_times[0]+vertical_times[-1])*.5
			await h.wait_seconds(float(beat.action.duration)*halfway)
			var traced:float=float(c.player.state.parts.get("mid_low_turn_0_v",{}).get("draw",0))
			check("41 first side guide draws before point",c.player.phase=="playing" and traced>0 and traced<1 and not shown("mid_low_side_points"))
			await shot("41-transfer-during")
			await h.wait_seconds(float(beat.action.duration))
			check("41 points appear once transfer settles",shown("mid_low_side_points") and not shown("mid_low_circle"))
		await finish();await h.frames(3)
		check("41 "+key+" settled geometry",c.player.state==c.player.after[i])
		check("41 "+key+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		if key=="shelf-points":
			check("41 circular section locates the two seam endpoints",shown("shelf_circle") and shown("shelf_top_points") and not shown("result_top_seam"))
		if key=="shelf-arc":
			check("41 shelf arc drawn before seam and layout circle cleared",shown("result_top_shelf") and not shown("result_top_seam") and not shown("shelf_circle"))
		if key in captures:await shot("41-"+key)
		if i<c.player.beats.size()-1:await h.key(KEY_D)
	check("41 all answer lines shown",solution.all(shown) and c.player.phase=="complete")
	check("41 aids cleared",not scene.entities.keys().any(func(k):return (k=="original_generator" or (not scene.entities[k].initial and k not in solution)) and shown(k)))
	check("41 dashed top seam",scene.entities.result_top_seam.paths.front[0].style=="dashed")
	await h.key(KEY_A);await finish()
	check("41 undo cleanup restores construction marks",shown("miter") and shown("axis_cross_side_points"))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("41 exit returns to task list",not c.active and entry.is_visible_in_tree())
	await h.click(entry);await h.frames(4)
	check("41 reopen restores givens",c.player.current==0 and not solution.any(shown))
	var yaw:float=c.space.yaw
	var center:Vector2=c.space.get_global_rect().get_center()
	var press:=InputEventMouseButton.new();press.button_index=MOUSE_BUTTON_LEFT;press.position=center;press.pressed=true
	r.get_viewport().push_input(press,true)
	var move:=InputEventMouseMotion.new();move.position=center;move.relative=Vector2(37,12);move.button_mask=MOUSE_BUTTON_MASK_LEFT
	r.get_viewport().push_input(move,true);await h.frames(2)
	press=press.duplicate();press.pressed=false;r.get_viewport().push_input(press,true)
	check("41 model rotates",not is_equal_approx(yaw,c.space.yaw))
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)

func run(root,input,window:String)->void:
	r=root;c=r.course_workspace;h=input;suffix=window
	r.open_map_example("intersection_plane");await h.frames(5)
	await h.click(c.nav.get_node("CourseNav_lessons"));await h.frames(4)
	check("previous supplemental task remains",is_instance_valid(c.task_grid.get_node_or_null("CourseTask_cut-prism-2-30")))
	await walk(38)
	await walk(39)
	await walk_notch()
	check("isolated and no focus",r.save_path=="user://qa-cone-cut-extra-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	FileAccess.open("res://qa/cone-cut-extra-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
	print("CONE_CUT_EXTRA ",checks.size()," checks")
	r.get_tree().quit(1 if checks.any(func(item):return not item.passed) else 0)
