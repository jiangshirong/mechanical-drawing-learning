extends RefCounted
# Evidence for a human teaching review. Assertions alone do not approve content.
var r
var c
var h
var checks:Array=[]
var pictures:Array=[]
var suffix:="normal"
func check(name:String,ok:bool)->void:checks.append({"check":name,"passed":ok})
func frames(n:=3)->void:await h.frames(n)
func shot(id:String,stage:String)->void:
	await frames();c.paper.queue_redraw();c.space.request_render();await RenderingServer.frame_post_draw
	var file:="beginner-"+id.replace(":","_")+"-"+stage+"-"+suffix+".png"
	r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)
	pictures.append({"beat":id,"stage":stage,"file":file,"text":c.current_beat.text,"scene":c.player.state.scene,"phase":c.player.phase})
func settle()->void:
	if c.player.phase in ["typing","playing"]:await h.key(KEY_D)
	if c.player.phase=="ready":await h.click(c.next);await h.key(KEY_D)
	if c.player.phase=="playing":await h.key(KEY_D)
func legacy_picture(d,chapter:String,stage:String)->void:
	await frames();r.queue_redraw();await RenderingServer.frame_post_draw
	var b:Dictionary=d.beats[d.current_beat]
	var file:String="beginner-legacy_"+chapter+"_"+b.id.replace(":","_")+"-"+stage+"-"+suffix+".png"
	r.get_viewport().get_texture().get_image().save_png("res://qa/"+file)
	pictures.append({"beat":chapter+":"+b.id,"stage":stage,"file":file,"text":b.text,"scene":b.get("scene","legacy"),"phase":d.phase})
func legacy_evidence()->void:
	var targets:Dictionary={"points":["planes:purpose","planes:names","relative:purpose","alignment:depth"],"line":["projection:purpose","intersection:both-clue"],"plane":["in-point:problem","in-point:level","complete:E-top"]}
	for chapter in targets:
		var config:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://模型/"+chapter+"_learning.json"))
		var wanted:Array=targets[chapter].duplicate()
		for group in config.concept:
			wanted.append(group.beats[0].id)
			wanted.append(group.beats[-1].id)
		var ordered:Array=[]
		for group in config.concept:
			for beat in group.beats:
				if beat.id in wanted and beat.id not in ordered:ordered.append(beat.id)
		targets[chapter]=ordered
	for chapter in targets:
		r.open_map_example(chapter);await frames()
		for target in targets[chapter]:
			r.set(chapter+"_step_id",target);r.course_host.enter(chapter);await frames()
			var d=r.course_host.controller()
			check(chapter+" "+target+" visible target",d.beats[d.current_beat].id==target)
			await h.key(KEY_D)
			if d.phase=="ready" and d.has_action():
				if chapter=="plane" and target=="in-point:level":
					await legacy_picture(d,chapter,"before");await h.click(d.next);await h.wait_seconds(2.1)
					check("plane familiar method really continues",d.phase=="playing" and d.sheet.canvas.progress>d.before_states[d.current_beat] and d.sheet.canvas.progress<d.after_states[d.current_beat])
					await legacy_picture(d,chapter,"during");await h.wait_seconds(2.3)
					check("plane continuous construction finishes naturally",d.phase=="settled")
				else:await h.click(d.next);await h.key(KEY_D)
			await legacy_picture(d,chapter,"settled");r.course_host.leave();await frames()
		r.show_knowledge_map();await frames()
func run(main)->void:
	r=main;c=r.course_workspace;h=load("res://line_practice_check.gd").new();h.r=r
	suffix="minimum" if "--minimum" in OS.get_cmdline_user_args() else "normal"
	DisplayServer.window_set_size(Vector2i(1060,720) if suffix=="minimum" else Vector2i(1440,900))
	await frames(8);r.states={};r.save_blocked=false;r.show_knowledge_map()
	if "--navigation" in OS.get_cmdline_user_args():
		await load("res://qa/navigation_check.gd").new().run(self);return
	if "--showcase" in OS.get_cmdline_user_args():
		await load("res://qa/showcase_check.gd").new().run(r,h,suffix);return
	if "--axonometric-layout" in OS.get_cmdline_user_args():
		await load("res://qa/axonometric_layout_check.gd").new().run(self);return
	if "--third-4-2" in OS.get_cmdline_user_args():
		await load("res://qa/third_4_2_check.gd").new().run(self);return
	if "--workbook" in OS.get_cmdline_user_args():
		await load("res://qa/workbook_check.gd").new().run(self);return
	if "--gearbox-8-9" in OS.get_cmdline_user_args():
		await load("res://qa/gearbox_8_9_check.gd").new().run(self);return
	if "--lesson-switch" in OS.get_cmdline_user_args():
		await load("res://qa/lesson_switch_check.gd").new().run(r,h,suffix);return
	if "--intersection-walkthrough" in OS.get_cmdline_user_args():
		await load("res://qa/intersection_walkthrough_check.gd").new().run(r,h,suffix);return
	if "--intersection-extra" in OS.get_cmdline_user_args():
		await load("res://qa/intersection_extra_check.gd").new().run(r,h,suffix);return
	if "--basic-extra" in OS.get_cmdline_user_args():
		await load("res://qa/basic_extra_check.gd").new().run(r,h,suffix);return
	if "--cut-extra" in OS.get_cmdline_user_args():
		await load("res://qa/cut_extra_check.gd").new().run(r,h,suffix);return
	if "--cone-cut-extra" in OS.get_cmdline_user_args():
		await load("res://qa/cone_cut_extra_check.gd").new().run(r,h,suffix);return
	if "--sphere-cut-extra" in OS.get_cmdline_user_args():
		await load("res://qa/sphere_cut_extra_check.gd").new().run(r,h,suffix);return
	if "--combination-extra" in OS.get_cmdline_user_args():
		await load("res://qa/combination_extra_check.gd").new().run(r,h,suffix);return
	if "--plane-extra" in OS.get_cmdline_user_args():
		await load("res://qa/plane_extra_check.gd").new().run(r,h,suffix);return
	if "--line-extra" in OS.get_cmdline_user_args():
		await load("res://qa/line_extra_check.gd").new().run(r,h,suffix);return
	if "--points-extra" in OS.get_cmdline_user_args():
		await load("res://qa/points_extra_check.gd").new().run(r,h,suffix);return
	if "--performance" in OS.get_cmdline_user_args():
		await load("res://qa/course_performance.gd").new().run(r,h,suffix);return
	if "--caption-width" in OS.get_cmdline_user_args():
		await caption_width();return
	if "--cut-entry" in OS.get_cmdline_user_args():
		await cut_entry();return
	if "--cut-walkthrough" in OS.get_cmdline_user_args():
		await cut_walkthrough();return
	if "--basic-entry" in OS.get_cmdline_user_args():
		await basic_entry();return
	if "--problem-copy" in OS.get_cmdline_user_args():
		await load("res://qa/problem_copy_runner.gd").new().run(r,suffix);return
	if "--construction-audit" in OS.get_cmdline_user_args():
		await construction_audit();return
	if "--combination-miter" in OS.get_cmdline_user_args():
		await combination_miter();return
	if "--method-review" in OS.get_cmdline_user_args():
		await load("res://qa/course_method_runner.gd").new().run(r,suffix);return
	var opening_only := "--opening-only" in OS.get_cmdline_user_args()
	var natural=["basic_solids:cone:point","intersection_plane:prism:remove","intersection_plane:cone:points","intersection_solids:inner:both-surfaces","combination:slope:parts","section:full:remove","section:half:cut","section:rotated:unfold","removed_section:key:outline","dimensions:meaning:datum","threads:meaning:pitch","gears:single:pitch0","bearings:structure:rings","bearings:assembly:shaft","requirements:hole:grade","requirements:perpendicular:units","roughness:meaning:profile"]
	for id in c.registry.chapters:
		if "--legacy-only" in OS.get_cmdline_user_args():continue
		if c.registry.chapters[id].legacy:continue
		print("BEGINNER_REVIEW ",suffix," ",id)
		r.open_map_example(id);await frames();await h.click(c.nav.get_node("CourseNav_concept"))
		var opening_counts: Array[int] = []
		var collect_count := func(n: int): opening_counts.append(n)
		c.player.characters.connect(collect_count)
		c.player.current=0;c.player.prepare();await frames()
		for i in range(1 if opening_only else c.player.beats.size()):
			var b:Dictionary=c.player.beats[i]
			check(b.id+" order",c.player.current==i)
			if b.has("camera"):check(b.id+" relevant cut faces camera",is_equal_approx(c.space.yaw,float(b.camera.yaw)))
			if b.has("setup"):check(b.id+" new context never shows previous scene",c.player.state.scene==b.scene)
			if i==0:
				var partial := func(n: int): return n>0 and n<c.copy.text.length()
				while c.player.phase=="typing" and not opening_counts.any(partial):
					await frames(1)
				check(b.id+" genuine typewriter",opening_counts.any(partial))
				c.player.characters.disconnect(collect_count)
			if b.id in natural:
				await h.key(KEY_D)
				if c.player.phase=="ready":
					await shot(b.id,"before");await h.click(c.next);await h.wait_seconds(float(b.action.get("duration",1.8))*.48)
					check(b.id+" intermediate real state",c.player.phase=="playing" and c.player.state!=c.player.before[i] and c.player.state!=c.player.after[i])
					await shot(b.id,"during");await h.wait_seconds(float(b.action.get("duration",1.8))*.6+.1)
					check(b.id+" natural completion",c.player.phase in ["settled","complete"] and c.player.state==c.player.after[i]);await shot(b.id,"after")
			await settle()
			check(b.id+" full text",c.copy.visible_characters<0 or c.copy.visible_characters>=c.copy.text.length())
			check(b.id+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
			check(b.id+" footer fits",r.get_global_rect().encloses(c.footer.get_global_rect()))
			check(b.id+" stable",c.player.state==c.player.after[i])
			if i==0 or (i>0 and b.group!=c.player.beats[i-1].group) or i==c.player.beats.size()-1 or (i+1<c.player.beats.size() and b.group!=c.player.beats[i+1].group):await shot(b.id,"settled")
			if i<c.player.beats.size()-1:await h.key(KEY_D)
		for old in c.course.concept.get("resume_aliases",{}):
			c.player.open(c.course.concept,old)
			check(old+" alias",c.player.beats[c.player.current].id==c.course.concept.resume_aliases[old])
		c.exit_lesson();c.leave_to_map();await frames()
	if not opening_only:await legacy_evidence()
	check("true viewport size",r.get_viewport().get_visible_rect().size==Vector2(DisplayServer.window_get_size()))
	check("isolated save",r.save_path=="user://qa-course-beginner.json")
	check("offscreen no focus",DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var report_prefix := "openings-" if opening_only else ("legacy-" if "--legacy-only" in OS.get_cmdline_user_args() else "")
	var report_suffix:String=report_prefix+suffix
	FileAccess.open("res://qa/course-beginner-"+report_suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures,"evidence_boundary":"Rendered contexts and natural intermediate states. Human content review is recorded separately."},"\t"))

func basic_entry()->void:
	check("isolated offscreen",r.save_path=="user://qa-course-beginner.json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	for group in ["prism","cylinder","cone","sphere"]:
		if "--caption-targets" in OS.get_cmdline_user_args() and group!="cylinder":continue
		r.open_map_example("basic_solids");await frames()
		var id:String="basic_solids:"+group+":context"
		r.states["course:basic_solids"]={"concept_step_id":id} if group!="prism" else {}
		await h.click(c.nav.get_node("CourseNav_concept"))
		check(id+" opened",c.active and c.current_beat.id==id)
		var body:Dictionary=c.space.pools[c.space.active_scene].nodes.body
		for frame in range(6):
			check(id+" opaque frame "+str(frame),body.root.visible and body.materials.all(func(m):return m.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED and is_equal_approx(m.albedo_color.a,1.0)))
			if frame==0:await shot(id,"entry")
			else:await frames(1)
		check(id+" only the solid is given",c.player.phase=="typing" and ["front","top","left"].all(func(v):return is_zero_approx(c.player.state.parts["body_"+v].visibility)))
		await settle()
		check(id+" final state",c.player.state==c.player.after[c.player.current])
		var stage_size:Vector2=c.stage.size
		while c.player.current+1<c.player.beats.size() and c.player.beats[c.player.current+1].group==c.current_beat.group:
			await h.key(KEY_D);await frames(1)
			var b:Dictionary=c.current_beat
			var cone_lines:Dictionary={"level":["point_height","cone_front_point"],"top-transfer":["cone_top_transfer","cone_top_point"],"point":["cone_side_transfer","point"]}
			var cone_line:Array=cone_lines.get(b.id.get_slice(":",2),[]) if group=="cone" else []
			if b.id.ends_with(":given"):
				check(b.id+" answer hidden",is_zero_approx(c.player.state.parts.point.visibility))
				if group=="cone":
					check(b.id+" common generator given in all views",c.player.state.parts.point_generator.visibility==1.0 and c.paper.scene.entities.point_generator.paths.size()==3)
					check(b.id+" front and top answers hidden",part_visibility("cone_front_point")==0.0 and part_visibility("cone_top_point")==0.0)
			var transfer:bool=b.id.ends_with("-generator")
			if b.id.contains(":view-") or b.id.ends_with(":point") or b.id.ends_with(":locate") or b.id.ends_with(":candidates") or b.id.ends_with(":diameter") or transfer or not cone_line.is_empty():
				await h.key(KEY_D)
				check(b.id+" waits for action",c.player.phase=="ready")
				await h.key(KEY_D);await h.wait_seconds(1.6 if b.id.ends_with(":side-generator") else .7)
				check(b.id+" natural intermediate",c.player.phase=="playing")
				if transfer:
					var view:String="left" if b.id.ends_with(":side-generator") else "front"
					check(b.id+" guide precedes the vertical",is_zero_approx(c.player.state.parts["generator_"+view].draw))
				if b.id.ends_with(":diameter"):
					check(b.id+" diameter projection precedes the circle",c.player.state.parts.diameter_transfer.draw>0 and is_zero_approx(c.player.state.parts.level.visibility))
				if b.id.ends_with(":candidates"):
					check(b.id+" correspondence precedes both candidates",c.player.state.parts.point_generator.draw>0 and is_zero_approx(c.player.state.parts.front_candidate.visibility) and is_zero_approx(c.player.state.parts.rear_candidate.visibility))
				if not cone_line.is_empty():
					var draw:float=c.player.state.parts[cone_line[0]].draw
					check(b.id+" line is growing before the point appears",draw>0.0 and draw<1.0 and part_visibility(cone_line[1])==0.0)
					if b.id.ends_with(":level"):
						check(b.id+" measured height is visible first",part_visibility("cone_height_measure")==1.0)
				await shot(b.id,"during")
				if not cone_line.is_empty():await h.wait_seconds(1.35)
			await settle()
			if not cone_line.is_empty():
				check(b.id+" finished line and point",c.player.state.parts[cone_line[0]].draw==1.0 and part_visibility(cone_line[1])==1.0)
				check(b.id+" no cutting circle",part_visibility("level")==0.0)
				if b.id.ends_with(":top-transfer") or b.id.ends_with(":point"):
					var points:Array=c.paper.scene.entities[cone_line[0]].sheet_paths[0].points
					var a2:Vector2=c.paper.sheet_point(points[0])
					var b2:Vector2=c.paper.sheet_point(points[1])
					var aligned:=is_equal_approx(a2.x,b2.x) and a2.y<b2.y if b.id.ends_with(":top-transfer") else is_equal_approx(a2.y,b2.y) and a2.x<b2.x
					check(b.id+" transfer aligned in the rendered views",aligned)
			check(b.id+" caption leaves both panes full height",is_equal_approx(c.space.size.y,stage_size.y) and is_equal_approx(c.paper.size.y,stage_size.y))
			if b.id=="basic_solids:prism:edges":
				var corner:Array=c.paper.scene.entities.edge_corner.dots.top[0]
				check(b.id+" projected corner is visible",is_equal_approx(c.player.state.parts.edge_corner.visibility,1.0) and c.paper.view_point(corner,"top")==Vector2(21,15))
			if b.id.ends_with(":candidates"):
				var entities:Dictionary=c.paper.scene.entities
				var front:Vector2=c.paper.at(entities.front_candidate.dots.top[0],"top")
				var rear:Vector2=c.paper.at(entities.rear_candidate.dots.top[0],"top")
				check(b.id+" candidates visible, front below rear",c.player.state.parts.front_candidate.visibility==1.0 and c.player.state.parts.rear_candidate.visibility==1.0 and front.y>rear.y and is_equal_approx(front.x,rear.x))
			check(b.id+" text fits",c.copy.get_content_height()<=c.copy.size.y+2 and r.get_global_rect().encloses(c.caption.get_global_rect()))
			await shot(b.id,"settled")
		c.exit_lesson();c.leave_to_map();await frames()
	await reading_caption()
	var report_prefix := "caption-targets-" if "--caption-targets" in OS.get_cmdline_user_args() else "basic-entry-"
	FileAccess.open("res://qa/"+report_prefix+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))

func part_visibility(id:String)->float:
	return float(c.player.state.parts.get(id,{}).get("visibility",c.paper.scene.entities.get(id,{}).get("initial",0)))

func reading_caption()->void:
	r.open_map_example("requirements");await frames()
	var reading_id := "dimensions:block:context"
	r.states["course:requirements"] = {"concept_step_id":reading_id}
	await h.click(c.nav.get_node("CourseNav_concept"));await settle();await frames()
	var figure:Dictionary = c.paper.scene.entities.figure
	var box:Array = figure.rect
	var a:Vector2 = c.paper.global_position + c.paper.at([box[0],box[1]],"front")
	var b:Vector2 = c.paper.global_position + c.paper.at([box[0]+box[2],box[1]+box[3]],"front")
	check("reading caption clears the figure",not Rect2(a,b-a).intersects(c.caption.get_global_rect()))
	await shot(reading_id,"floating-caption")
	c.exit_lesson();c.leave_to_map();await frames()

func caption_width()->void:
	check("isolated offscreen",r.save_path=="user://qa-course-beginner.json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var id := "intersection_plane:prism:check"
	r.open_map_example("intersection_plane");await frames()
	r.states["course:intersection_plane"]={"concept_step_id":id}
	await h.click(c.nav.get_node("CourseNav_concept"));await settle();await frames()
	check("prism review opened",c.active and c.current_beat.id==id)
	var width:float=c.caption.size.x
	check("prism review uses available width",width>=280.0)
	check("prism review caption fits",c.copy.get_content_height()<=c.copy.size.y+2 and c.stage.get_global_rect().encloses(c.caption.get_global_rect()))
	await shot(id,"caption-width")
	c.exit_lesson();c.leave_to_map();await frames()
	await reading_caption()
	FileAccess.open("res://qa/caption-width-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures,"prism_width":width},"\t"))

func cut_entry()->void:
	check("isolated offscreen",r.save_path=="user://qa-cut-entry-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	r.open_map_example("intersection_plane");await frames()
	r.states["course:intersection_plane"]={}
	await h.click(c.nav.get_node("CourseNav_concept"))
	check("starts with concept",c.current_beat.id=="intersection_plane:meaning:context" and c.space.is_visible_in_tree() and not c.paper.is_visible_in_tree())
	for stage in ["context","plane","section","line"]:
		check("concept step "+stage,c.current_beat.id=="intersection_plane:meaning:"+stage)
		if stage in ["section","line"]:
			await h.key(KEY_D)
			check(stage+" waits for D",c.player.phase=="ready")
			await h.key(KEY_D);await h.wait_seconds(.48)
			var parts:Dictionary=c.player.state.parts
			check(stage+" runs naturally",c.player.phase=="playing")
			if stage=="section":
				check("opaque pieces separate before showing section",parts.prism.visibility==0 and parts.retained.visibility==1 and parts.removed.visibility==1 and parts.removed.move[2]>0 and parts.section_face.visibility==0)
			else:
				check("only part of the perimeter is traced",parts.intersection.draw>0 and parts.intersection.draw<1 and parts.section_face.visibility==1 and parts.intersection_ink.visibility==0)
			await shot(c.current_beat.id,"during")
			await h.wait_seconds(1.5)
			check(stage+" settles naturally",c.player.phase=="settled")
		await settle();await frames()
		var parts:Dictionary=c.player.state.parts
		var expected:Dictionary={
			"context":["prism"],"plane":["prism","cutting_plane"],
			"section":["retained","section_face"],"line":["retained","section_face","intersection","intersection_ink"],
		}
		check(stage+" shows only current evidence",parts.keys().filter(func(k):return parts[k].visibility>.01)==expected[stage])
		check(stage+" concept caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
		await shot(c.current_beat.id,"settled")
		if stage=="line":
			await h.key(KEY_A);await frames()
			check("previous restores pre-cut state",c.current_beat.id.ends_with(":section") and c.player.state.parts.cutting_plane.visibility==1 and c.player.state.parts.intersection.visibility==0)
			await settle()
			await h.key(KEY_D);await settle()
		await h.key(KEY_D);await frames()
	for group in range(1,5):
		if group>1:
			c.player.jump(group);await frames(1)
		var id:String=c.current_beat.id
		check(id+" opened",c.active and c.paper.is_visible_in_tree() and c.current_beat.group==group and id.ends_with(":context"))
		await sample_cut_entry(id)
	c.exit_lesson();await frames()
	await h.click(c.nav.get_node("CourseNav_lessons"));await frames()
	await h.click(c.task_grid.get_node("CourseTask_cut-cylinder"))
	var task_id:String=c.current_beat.id
	check("cylinder task opened",c.active and task_id=="cut-cylinder:intersection_plane:cylinder:context")
	await sample_cut_entry(task_id)
	c.exit_lesson();c.leave_to_map();await frames()
	FileAccess.open("res://qa/cut-entry-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))

func sample_cut_entry(id:String)->void:
	for sample in range(7):
		var nodes:Dictionary=c.space.pools[c.space.active_scene].nodes
		for piece in ["retained","removed"]:
			var part:Dictionary=nodes[piece]
			check(id+" "+piece+" opaque at sample "+str(sample),part.root.visible and part.materials.all(func(m):return m.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED and is_equal_approx(m.albedo_color.a,1.0)))
		if sample==2:await shot(id,"entering")
		if sample<6:await h.wait_seconds(.08)
	await settle()
	await shot(id,"entry-settled")

func cut_walkthrough()->void:
	check("isolated offscreen",r.save_path=="user://qa-course-beginner.json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	for group in ["prism","cylinder","cone","sphere"]:
		if "--prism-finish" in OS.get_cmdline_user_args() and group!="prism":continue
		r.open_map_example("intersection_plane");await frames()
		var id:="intersection_plane:"+str(group)+":context"
		r.states["course:intersection_plane"]={"concept_step_id":id}
		await h.click(c.nav.get_node("CourseNav_concept"));await settle()
		check(id+" entered through lesson",c.active and c.current_beat.id==id)
		await shot(id,"settled")
		while c.player.current+1<c.player.beats.size() and c.player.beats[c.player.current+1].group==c.current_beat.group:
			await h.key(KEY_D);await frames(2)
			var b:Dictionary=c.current_beat
			var name:String=b.id.get_slice(":",2)
			var target:String="top" if group=="cone" else "left"
			if name in ["front-point","depth","points","top-point","section-circle","base-points","base-edges","land-depth","land-height","land-edges","back-depth","back-edges"]:
				await h.key(KEY_D)
				check(b.id+" waits to draw",c.player.phase=="ready")
				check(b.id+" final outline hidden",is_zero_approx(c.player.state.parts["result_"+target].visibility))
				await h.key(KEY_D);await h.wait_seconds(.52)
				check(b.id+" real intermediate",c.player.phase=="playing" and c.player.state!=c.player.after[c.player.current])
				if name=="depth" and group!="cone":
					check(b.id+" side vertical not yet drawn",is_zero_approx(c.player.state.parts.walk_carrier.visibility))
				await shot(b.id,"during")
			await settle();await frames(2)
			if name=="land-height":
				check(b.id+" corners precede land edges",c.player.state.parts.draft_land_points.visibility==1.0 and is_zero_approx(c.player.state.parts.draft_land_cap.visibility))
			if name=="back-depth":
				check(b.id+" corners precede hidden edges",c.player.state.parts.draft_back_points.visibility==1.0 and is_zero_approx(c.player.state.parts.draft_back_edges.visibility))
			if name=="answer" and group=="prism":
				check(b.id+" constructed outline persists",is_zero_approx(c.player.state.parts.result_left.visibility) and ["draft_bottom","draft_uprights","draft_land_cap","draft_land_shoulder","draft_land_uprights","draft_back_edges"].all(func(k):return c.player.state.parts[k].visibility==1.0))
			check(b.id+" caption fits",c.copy.get_content_height()<=c.copy.size.y+2 and c.stage.get_global_rect().encloses(c.caption.get_global_rect()))
			await shot(b.id,"settled")
		c.exit_lesson();c.leave_to_map();await frames()
	var report_prefix:="cut-prism-finish-" if "--prism-finish" in OS.get_cmdline_user_args() else "cut-walkthrough-"
	FileAccess.open("res://qa/"+report_prefix+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))

func combination_miter()->void:
	check("isolated offscreen",r.save_path=="user://qa-combination-miter-"+suffix+".json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	r.open_map_example("combination");await frames()
	await h.click(c.nav.get_node("CourseNav_concept"))
	c.player.jump(0);await frames()
	var entities:Dictionary=c.paper.scene.entities
	var key_at:Dictionary=entities.miter_start.sheet_mark.at
	var top:Vector2=c.paper.sheet_point(entities.miter_reference.sheet_paths[0].points[0])
	var start:Vector2=c.paper.sheet_point(key_at)
	var end:Vector2=c.paper.sheet_point(entities.corner_miter.sheet_paths[0].points[1])
	var shown:=func(id):return c.player.state.parts.get(id,{}).get("visibility",0)>.02
	check("two views suffice to lay out K and true 45 degrees",top.x<start.x and is_equal_approx(top.y,start.y) and end.x>start.x and absf(end.x-start.x-(end.y-start.y))<.01)
	for key:String in ["context","parts","miter-start","miter-place","miter-draw","point-height","point-depth","outer"]:
		var id:="combination:slope:"+key
		check(id+" in sequence",c.current_beat.id==id)
		if key in ["miter-start","miter-place","miter-draw","point-depth"]:
			await h.key(KEY_D)
			check(id+" waits for drawing",c.player.phase=="ready" and not shown.call("derived_corner"))
			if key!="point-depth":check(id+" diagonal initially absent",not shown.call("corner_miter"))
			await h.click(c.next)
			await h.wait_seconds(float(c.current_beat.action.duration)*(.25 if key=="miter-start" else .48))
			match key:
				"miter-start":check("edge extends before K appears",shown.call("miter_reference") and not shown.call("miter_start"))
				"miter-place":check("ruler moves before ink",shown.call("miter_set_square") and c.player.state.parts.miter_set_square.angle<89.9 and not shown.call("corner_miter"))
				"miter-draw":check("pencil travels while ruler is held at K",shown.call("miter_set_square") and c.player.state.parts.corner_miter.draw>.01 and c.player.state.parts.corner_miter.draw<.99)
				"point-depth":check("transfer precedes result",shown.call("corner_depth") and not shown.call("derived_corner"))
			await shot(id,"during")
		await settle();await frames()
		if key.begins_with("miter-") or key=="point-depth":
			check(id+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
			check(id+" K clear",not c.caption.get_global_rect().grow(8).has_point(c.paper.global_position+start))
			await shot(id,"settled")
		if key=="miter-start":
			var given:=Rect2(c.paper.global_position+c.paper.at([-40,30],"top"),Vector2.ZERO).expand(c.paper.global_position+c.paper.at([40,-30],"top"))
			check("caption leaves entire given top view clear",not c.caption.get_global_rect().intersects(given))
		if key=="miter-place":
			var tool:Dictionary=entities.miter_set_square.paper_tool
			var xf:Transform2D=c.paper.tool_transform(tool,c.player.state.parts.miter_set_square)
			var tip:Vector2=xf*Vector2(tool.outline[2][0],tool.outline[2][1])
			var far:Vector2=xf*Vector2(tool.outline[1][0],tool.outline[1][1])
			check("hypotenuse fits both construction endpoints",tip.distance_to(start)<.05 and far.distance_to(end)<.05)
		if key=="miter-draw":check("ink remains after lifting ruler",shown.call("corner_miter") and not shown.call("miter_set_square"))
		if key=="point-depth":check("result after transfer",shown.call("derived_corner"))
		if key=="outer":
			check("guides clear for outline",not shown.call("corner_miter") and not shown.call("miter_start") and not shown.call("miter_reference") and not shown.call("miter_set_square"))
		else:await h.key(KEY_D)
	c.exit_lesson();c.leave_to_map();await frames()
	FileAccess.open("res://qa/combination-miter-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))

func construction_audit()->void:
	check("isolated offscreen",r.save_path=="user://qa-course-beginner.json" and DisplayServer.window_get_position().x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS))
	var plans:Dictionary={
		"intersection_solids":{
			"inner:both-surfaces":["lesson_hole_turn_h","lesson_hole_side_projector"],
			"inner:side-hits":["lesson_hole_side_ring","lesson_hole_side_dots"],
			"inner:front-hits":["lesson_hole_level_0","lesson_hole_front_dots"],
			"shell:outer-depth":["lesson_outer_turn_h","lesson_outer_side_projector"],
			"shell:outer-height":["lesson_outer_level_0","lesson_outer_front_dots"],
			"shell:inner-height":["lesson_inner_level_0","lesson_inner_front_dots"],
		},
		"combination":{
			"slope:point-height":["known_corner_front","height_carrier"],
			"slope:point-depth":["corner_depth","derived_corner"],
		},
		"gears":{
			"pair:centres":["centre_distance","addendum0"],
		},
	}
	for chapter in plans:
		r.open_map_example(chapter);await frames()
		await h.click(c.nav.get_node("CourseNav_concept"))
		for short_id in plans[chapter]:
			var id:String=chapter+":"+short_id
			c.player.open(c.course.concept,id);await frames();await h.key(KEY_D)
			check(id+" ready",c.current_beat.id==id and c.player.phase=="ready")
			var visible_key:String=plans[chapter][short_id][0]
			var hidden_key:String=plans[chapter][short_id][1]
			check(id+" result hidden before next",is_zero_approx(c.player.state.parts[hidden_key].visibility))
			var duration:float=c.current_beat.action.get("duration",1.8)
			var at:float=.34
			if chapter=="intersection_solids":
				var times:Array=[]
				for frame in c.current_beat.action.keyframes:
					if float(frame.parts.get(visible_key,{}).get("visibility",0))==1:
						times.append(float(frame.at))
				at=(times[0]+times[-1])*.5
			if short_id=="slope:point-height":at=.2
			await h.click(c.next);await h.wait_seconds(duration*at)
			check(id+" result waits behind its guide",c.player.phase=="playing" and c.player.state.parts[visible_key].visibility>.1 and is_zero_approx(c.player.state.parts[hidden_key].visibility))
			if short_id=="slope:point-depth":
				var xy:Vector2=c.paper.global_position+c.paper.at([0,-30],"top")
				check(id+" caption leaves bottom outline visible",not c.caption.get_global_rect().grow(2).has_point(xy))
			await shot(id,"audit-during")
			await h.wait_seconds(duration*(1.0-at)+.2)
			check(id+" reaches final state",c.player.phase in ["settled","complete"] and c.player.state==c.player.after[c.player.current])
			check(id+" caption fits",c.stage.get_global_rect().encloses(c.caption.get_global_rect()) and c.copy.get_content_height()<=c.copy.size.y+2)
			await shot(id,"audit-after")
		c.exit_lesson();c.leave_to_map();await frames()
	FileAccess.open("res://qa/construction-audit-"+suffix+".json",FileAccess.WRITE).store_string(JSON.stringify({"checks":checks,"pictures":pictures},"\t"))
