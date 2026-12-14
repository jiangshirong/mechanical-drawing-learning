extends Control
const UI=preload("res://ui_style.gd")
const CaptionPlacement=preload("res://course_caption_placement.gd")
const AxisNotation=preload("res://axis_notation.gd")
var r
var registry:Dictionary={}
var chapter:Dictionary={}
var course:Dictionary={}
var scenes:Dictionary={}
var player
var space
var paper
var column:VBoxContainer
var nav:HBoxContainer
var source_buttons:HBoxContainer
var stage:HBoxContainer
var model_column:VBoxContainer
var paper_column:VBoxContainer
var caption:PanelContainer
var copy:RichTextLabel
var problem_title:Label
var footer:HBoxContainer
var progress
var previous:Button
var next:Button
var tasks:ScrollContainer
var task_grid:GridContainer
var filters:HBoxContainer
var topic_picker:OptionButton
var alias_resume:=""
var mode:="observe"
var active:=false
var scene_id:=""
var current_task:Dictionary={}
var current_beat:Dictionary={}
var observation:Dictionary={}
var lesson_return:="observe"
var held:Dictionary={}
var entered_from_legacy:=false
var source_overlay:PanelContainer
var source_texture:TextureRect
var source_view
var current_source:=""
var config:Dictionary={"statement":""}
var scene_tabs:HBoxContainer
var film:HBoxContainer
var film_scroll:ScrollContainer
var title_block:VBoxContainer
var paper_heading:PanelContainer
var observation_id:=""
var observations:Dictionary={}
var caption_layout_pending:=false

func _ready()->void:
	name="CourseWorkspace";set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	registry=JSON.parse_string(FileAccess.get_file_as_string("res://模型/course_registry.json"))
	preload("res://course_migration.gd").migrate(r.states,registry)
	var background:=ColorRect.new();background.color=UI.BACKGROUND;background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);background.mouse_filter=Control.MOUSE_FILTER_IGNORE;add_child(background)
	var margin:=MarginContainer.new();margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left","right","top","bottom"]:margin.add_theme_constant_override("margin_"+side,22)
	add_child(margin);column=VBoxContainer.new();column.add_theme_constant_override("separation",12);margin.add_child(column)
	var actions := {}
	for destination in ["map","observe","lessons","concept"]:
		actions[destination]=navigate.bind(destination)
	nav=r.chapter_navigation(actions,"observe","CourseNav_");column.add_child(nav)
	source_buttons=HBoxContainer.new();nav.add_tools(source_buttons)
	for item in [["原题","question"],["参考依据","answer"]]:
		var b:Button=r.btn(item[0],show_source.bind(item[1]));b.focus_mode=Control.FOCUS_NONE;r.register_developer_button(b);source_buttons.add_child(b)
	title_block=UI.task_legend();column.add_child(title_block)
	caption=PanelContainer.new();add_child(caption)
	var texts:=VBoxContainer.new();texts.add_theme_constant_override("separation",5);caption.add_child(texts)
	problem_title=Label.new();problem_title.text="问题";problem_title.add_theme_color_override("font_color",Color("203f54"));problem_title.add_theme_font_size_override("font_size",16);texts.add_child(problem_title)
	copy=RichTextLabel.new();copy.selection_enabled=true;copy.context_menu_enabled=true;copy.fit_content=true;copy.scroll_active=false;copy.focus_mode=Control.FOCUS_CLICK;copy.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;copy.add_theme_color_override("default_color",Color("263747"));copy.add_theme_font_size_override("normal_font_size",20);copy.add_theme_font_size_override("bold_font_size",20);texts.add_child(copy)
	copy.custom_minimum_size.x=246
	copy.drag_and_drop_selection_enabled=false;copy.mouse_default_cursor_shape=Control.CURSOR_IBEAM;copy.add_theme_color_override("selection_color",Color("779bb5"));copy.add_theme_color_override("font_selected_color",Color("102e44"))
	stage=HBoxContainer.new();stage.add_theme_constant_override("separation",14);stage.size_flags_vertical=Control.SIZE_EXPAND_FILL;column.add_child(stage)
	model_column=VBoxContainer.new();paper_column=VBoxContainer.new()
	for pane in [model_column,paper_column]:
		pane.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		pane.add_theme_constant_override("separation",0)
		stage.add_child(pane)
	paper_column.size_flags_stretch_ratio=1.05
	paper_heading=UI.pane_heading("图纸","",true);paper_column.add_child(paper_heading)
	space=preload("res://course_space.gd").new();space.size_flags_horizontal=Control.SIZE_EXPAND_FILL;space.size_flags_vertical=Control.SIZE_EXPAND_FILL;model_column.add_child(space)
	paper=preload("res://course_canvas.gd").new();paper.size_flags_horizontal=Control.SIZE_EXPAND_FILL;paper.size_flags_vertical=Control.SIZE_EXPAND_FILL;paper_column.add_child(paper)
	paper.point_selected.connect(func(point):space.set_marker(point);remember_observe())
	space.point_selected.connect(func(point):paper.marker=point;paper.queue_redraw();space.set_marker(point);remember_observe())
	space.projection_view_selected.connect(func():queue_caption_layout();remember_observe())
	move_child(caption,get_child_count()-1)
	title_block.add_theme_constant_override("separation",5)
	filters=HBoxContainer.new()
	filters.add_theme_constant_override("separation",9)
	title_block.add_child(filters)
	tasks=ScrollContainer.new();tasks.size_flags_vertical=Control.SIZE_EXPAND_FILL;column.add_child(tasks)
	task_grid=GridContainer.new();task_grid.columns=1;task_grid.add_theme_constant_override("v_separation",9);task_grid.size_flags_horizontal=Control.SIZE_EXPAND_FILL;tasks.add_child(task_grid)
	film=HBoxContainer.new();film.add_theme_constant_override("separation",14);column.add_child(film)
	var film_label:Label=r.label("观察对象",15);film_label.add_theme_color_override("font_color",UI.MUTED);film.add_child(film_label)
	film_scroll=ScrollContainer.new();film_scroll.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	film_scroll.vertical_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	film_scroll.follow_focus=true;film.add_child(film_scroll)
	scene_tabs=HBoxContainer.new();scene_tabs.add_theme_constant_override("separation",10);film_scroll.add_child(scene_tabs)
	film_scroll.gui_input.connect(scroll_objects)
	film_scroll.resized.connect(reveal_observation.call_deferred)
	footer=HBoxContainer.new();footer.add_theme_constant_override("separation",10);column.add_child(footer)
	topic_picker=OptionButton.new()
	topic_picker.focus_mode=Control.FOCUS_NONE
	topic_picker.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	topic_picker.tooltip_text="切换主题，继续上次的讲解"
	topic_picker.item_selected.connect(select_topic)
	footer.add_child(topic_picker)
	progress=preload("res://points_progress.gd").new();progress.size_flags_horizontal=Control.SIZE_EXPAND_FILL;footer.add_child(progress);progress.chapter_chosen.connect(func(i):player.jump(i))
	previous=r.btn("上一步",func():player.retreat());previous.name="CoursePrevious";previous.focus_mode=Control.FOCUS_NONE;footer.add_child(previous)
	footer.add_child(r.label("A",16));next=r.btn("下一步",func():player.advance());next.name="CourseNext";next.focus_mode=Control.FOCUS_NONE;footer.add_child(next);footer.add_child(r.label("D",16))
	for b in [previous,next]:
		b.custom_minimum_size=Vector2(92,42)
		UI.teaching_navigation(b)
	player=preload("res://course_player.gd").new();add_child(player)
	player.prepared.connect(on_prepared);player.characters.connect(func(n):copy.visible_characters=AxisNotation.visible_count(current_beat.get("text",""),n))
	player.state_changed.connect(on_state);player.phase_changed.connect(on_phase);player.navigation_requested.connect(reset_lesson_camera)
	source_overlay=PanelContainer.new();source_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);source_overlay.offset_left=24;source_overlay.offset_right=-24;source_overlay.offset_top=24;source_overlay.offset_bottom=-24;add_child(source_overlay)
	var source_column:=VBoxContainer.new();source_overlay.add_child(source_column)
	var close:Button=r.btn("✕",func():source_overlay.hide());close.size_flags_horizontal=Control.SIZE_SHRINK_END;source_column.add_child(close)
	source_view=preload("res://pan_zoom.gd").new();source_view.size_flags_vertical=Control.SIZE_EXPAND_FILL;source_column.add_child(source_view)
	source_texture=TextureRect.new();source_texture.expand_mode=TextureRect.EXPAND_IGNORE_SIZE;source_texture.mouse_filter=Control.MOUSE_FILTER_IGNORE;source_view.attach(source_texture,Vector2(800,600),"contain");source_overlay.hide()
	paper.resized.connect(queue_caption_layout)
	space.resized.connect(queue_caption_layout)
	caption.resized.connect(keep_caption_in_stage)
	hide()

func has_chapter(id:String)->bool:
	var target:String=registry.get("aliases",{}).get(id,{}).get("chapter",id)
	return registry.get("chapters",{}).has(target) and not registry.chapters[target].get("legacy",false)

func open_supplemental_task(task_id:String)->void:
	var id:String=r.data.get("id","")
	if r.presentation_active() or id not in ["points","line","plane"]:return
	var filename:String="plane_extra_questions.json" if id=="plane" else id+"_questions.json"
	var extra:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://模型/"+filename))
	for task in extra.tasks:
		if task.id!=task_id:continue
		chapter=registry.chapters[id];course=extra;current_task=task
		for key in course.scenes:
			if not scenes.has(key):scenes[key]=JSON.parse_string(FileAccess.get_file_as_string("res://"+course.scenes[key]))
		r.remember_current();r.hide_source();r.free_shell.hide();r.practice_shell.hide();r.chapter_lessons.hide()
		r.observer.interaction_enabled=false;r.paper.picking_enabled=false
		r.line_workspace.hide();r.plane_questions.hide()
		mode="question";lesson_return=id+"-list";current_beat={};show()
		begin(task.lesson)
		return
func open(id:String)->void:
	lesson_return=""
	var target:String=registry.get("aliases",{}).get(id,{}).get("chapter",id)
	r.last_chapter=target
	chapter=registry.chapters[target];course=JSON.parse_string(FileAccess.get_file_as_string("res://"+chapter.course))
	for key in course.scenes:
		if not scenes.has(key):scenes[key]=JSON.parse_string(FileAccess.get_file_as_string("res://"+course.scenes[key]))
	var state:Dictionary=r.states.get("course:"+target,{})
	observations=state.get("observations",{}).duplicate(true)
	observation_id=registry.get("aliases",{}).get(id,{}).get("group",state.get("observation_id",course.observations[0].id))
	observation=observations.get(observation_id,state.get("observation",{}) if observation_id==state.get("observation_id",observation_id) else {}).duplicate(true)
	alias_resume=""
	if target!=id:
		for topic in course.get("topics",[]):
			if topic.count==0:continue
			var first:Dictionary=course.concept.groups[topic.first]
			if first.beats[0].id.begins_with(id+":"):
				alias_resume=state.get("topic_steps",{}).get(first.id,first.beats[0].id)
				break
	current_task={}
	for task in course.tasks:
		if task.id==state.get("question_task_id",""):current_task=task;break
	r.remember_current();r.knowledge_map.hide();r.free_shell.hide();r.practice_shell.hide();r.plane_questions.hide();r.chapter_lessons.clear();r.line_workspace.hide();r.hide_source();r.map_active=false
	r.observer.interaction_enabled=false;r.paper.picking_enabled=false
	show();mode="observe";active=false
	for child in task_grid.get_children():task_grid.remove_child(child);child.queue_free()
	for child in scene_tabs.get_children():scene_tabs.remove_child(child);child.queue_free()
	for item in course.observations:
		var b:Button=r.btn(item.title,choose_observation.bind(item.id))
		b.name="Scene_"+item.id;b.toggle_mode=true;UI.mark_current(b)
		b.custom_minimum_size=Vector2(140,50)
		b.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
		var path:String="res://assets/observation_previews/%s.png" % item.get("preview",chapter.id+"-"+item.id)
		if ResourceLoader.exists(path):
			b.icon=load(path);b.add_theme_constant_override("icon_max_width",48)
			b.add_theme_constant_override("h_separation",10)
		scene_tabs.add_child(b)
	for task in course.tasks:
		var b:Button=r.btn(task.title,start_task.bind(task.id));UI.task_entry(b);b.focus_mode=Control.FOCUS_NONE;b.name="CourseTask_"+task.id;task_grid.add_child(b)
	configure_topics()
	observe()

func configure_topics()->void:
	for child in filters.get_children():
		filters.remove_child(child)
		child.queue_free()
	topic_picker.clear()
	var topics:Array=course.get("topics",[])
	filters.visible=not topics.is_empty()
	tasks.scroll_vertical=0
	if topics.is_empty():return
	for i in range(-1,topics.size()):
		var label:String="全部" if i<0 else topics[i].title
		var count:int=course.tasks.size() if i<0 else topics[i].tasks.size()
		var b:Button=r.btn("%s  %d" % [label,count],filter_tasks.bind(i))
		b.name="Filter_"+str(i+1)
		b.toggle_mode=true
		b.focus_mode=Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size",16)
		b.custom_minimum_size.y=38
		UI.mark_current(b)
		filters.add_child(b)
		if i>=0 and topics[i].count>0:
			topic_picker.add_item(label,i)
	filter_tasks(-1)

func filter_tasks(index:int)->void:
	for b in filters.get_children():b.set_pressed_no_signal(b.get_index()==index+1)
	for task in course.tasks:
		task_grid.get_node("CourseTask_"+task.id).visible=index<0 or task.id in course.topics[index].tasks
	tasks.scroll_vertical=0

func select_topic(index:int)->void:
	if not active or mode!="concept":return
	var topic:Dictionary=course.topics[topic_picker.get_item_id(index)]
	var key:String=course.concept.groups[topic.first].id
	var step:String=r.states.get("course:"+chapter.id,{}).get("topic_steps",{}).get(key,"")
	for i in range(player.beats.size()):
		if player.beats[i].id==step:
			player.navigation_requested.emit()
			player.current=i
			player.prepare()
			return
	player.jump(topic.first)

func remember_topic(saved:Dictionary)->void:
	for i in range(topic_picker.item_count):
		var topic:Dictionary=course.topics[topic_picker.get_item_id(i)]
		if current_beat.group>=topic.first and current_beat.group<topic.first+topic.count:
			topic_picker.select(i)
			if not saved.has("topic_steps"):saved.topic_steps={}
			saved.topic_steps[course.concept.groups[topic.first].id]=current_beat.id
			break

func scroll_objects(event:InputEvent)->void:
	if event is InputEventMouseButton and event.pressed and film_scroll.get_h_scroll_bar().visible:
		if event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
			film_scroll.scroll_horizontal+=int(100*event.factor)*(1 if event.button_index==MOUSE_BUTTON_WHEEL_DOWN else -1)
			film_scroll.accept_event()

func reveal_observation()->void:
	if film.is_visible_in_tree():
		var selected:=scene_tabs.get_node_or_null("Scene_"+observation_id) as Button
		if selected:film_scroll.ensure_control_visible(selected)

func choose_observation(id:String)->void:
	if active:return
	remember_observe();observation_id=id;observation=observations.get(id,{}).duplicate(true);observe();save_progress()
func queue_caption_layout()->void:
	if caption_layout_pending:return
	caption_layout_pending=true
	layout_copy.call_deferred()
func layout_copy()->void:
	caption_layout_pending=false
	if not active or current_beat.is_empty() or stage.size.x<1:return
	CaptionPlacement.place(self)
	keep_caption_in_stage()
func keep_caption_in_stage()->void:
	if not active or stage.size.x<1:return
	var bounds:=stage.get_global_rect().grow(-10)
	caption.global_position=caption.global_position.clamp(bounds.position,(bounds.end-caption.size).max(bounds.position))
func save_progress()->void:
	if lesson_return in ["points-list","line-list","plane-list"]:return
	var key:String="course:"+chapter.id
	var saved:Dictionary=r.states.get(key,{})
	if mode=="concept" and active:
		saved["concept_step_id"]=player.beats[player.current].id
		if topic_picker.visible:remember_topic(saved)
	if not current_task.is_empty():saved["question_task_id"]=current_task.id
	saved["observation_id"]=observation_id
	saved["observation"]=observation.duplicate(true);saved["observations"]=observations.duplicate(true);r.states[key]=saved;r.schedule_save()
func remember_observe()->void:
	if mode=="observe" and visible:
		observation={"yaw":space.yaw,"pitch":space.pitch,"zoom":paper.zoom,"pan":[paper.pan.x,paper.pan.y],"marker":paper.marker.duplicate()};observations[observation_id]=observation.duplicate(true);save_progress()
func observe()->void:
	if active:return
	mode="observe";nav.show();film.show();title_block.hide();caption.hide();tasks.hide();stage.show();footer.hide()
	paper_heading.show()
	var initial:Dictionary=course.observe
	for item in course.observations:
		if item.id==observation_id:
			initial=item.state;break
	for child in scene_tabs.get_children():child.set_pressed_no_signal(child.name=="Scene_"+observation_id)
	current_beat={"focus":[]};on_state(initial)
	space.yaw=observation.get("yaw",.65);space.pitch=observation.get("pitch",.42);space.update_camera()
	paper.zoom=observation.get("zoom",1);var p:Array=observation.get("pan",[0,0]);paper.pan=Vector2(p[0],p[1]);paper.exploring=true;paper.marker=observation.get("marker",[]).duplicate();space.picking_enabled=true;space.set_marker(paper.marker);paper.queue_redraw()
	var views:Array=scenes[scene_id].get("views",[])
	paper_heading.get_node("Row/Heading").text="三面投影" if views.has("front") and views.has("top") and views.has("left") else "图纸"
	paper_heading.get_node("Row/Hint").text="V / W / H" if views.has("front") and views.has("top") and views.has("left") else ""
	reveal_observation.call_deferred()
	mark_nav("observe")
func mark_nav(current:String)->void:
	r.mark_navigation(nav,current,"CourseNav_")

func navigate(destination:String)->void:
	if destination==mode:
		mark_nav(destination)
		return
	if active:
		if chapter.get("legacy",false):
			r.navigate_legacy_lesson(destination)
			return
		close_player()
	match destination:
		"map":leave_to_map()
		"observe":observe()
		"lessons":show_tasks()
		"concept":start_concept()
func show_tasks()->void:
	if active:return
	remember_observe();mode="lessons";nav.show();film.hide();caption.hide();stage.hide();footer.hide();tasks.show();mark_nav("lessons")
	title_block.show()
func start_concept()->void:
	if active:return
	remember_observe();lesson_return="lessons" if mode=="question" else mode;mode="concept";current_task={}
	var resume:String=r.states.get("course:"+chapter.id,{}).get("concept_step_id","")
	if resume.is_empty() and chapter.id=="section":resume=r.states.get("section",{}).get("guide_step_id","")
	if not alias_resume.is_empty():
		resume=alias_resume
		alias_resume=""
	begin(course.concept,resume)
func start_task(id:String)->void:
	if active:return
	for task in course.tasks:
		if task.id==id:
			current_task=task;lesson_return="lessons";mode="question";save_progress();begin(task.lesson);return
func begin(lesson:Dictionary,resume:="")->void:
	active=true;source_buttons.hide();film.hide();tasks.hide();stage.show();caption.show();footer.show();paper.exploring=false;space.picking_enabled=false;space.set_marker([])
	title_block.hide();paper_heading.hide()
	mark_nav("concept" if mode=="concept" else "lessons")
	paper.zoom=1;paper.pan=Vector2.ZERO
	topic_picker.visible=mode=="concept" and topic_picker.item_count>1
	progress.configure(lesson.groups);player.open(lesson,resume)
func on_prepared(beat:Dictionary,_index:int)->void:
	current_beat=beat;AxisNotation.set_copy(copy,beat.text);copy.deselect();problem_title.visible=beat.get("kind","")=="problem"
	var style:=UI.card("e7d7bc" if problem_title.visible else "eeece3","bc925a" if problem_title.visible else "b9b9ae",6,1)
	style.content_margin_left=16;style.content_margin_right=16;style.content_margin_top=10;style.content_margin_bottom=10
	if problem_title.visible:style.border_width_left=4
	caption.add_theme_stylebox_override("panel",style);progress.set_current(beat.group)
	reset_lesson_camera()
	queue_caption_layout();save_progress()
func reset_lesson_camera()->void:
	var view:Dictionary=current_beat.get("camera",{})
	space.yaw=float(view.get("yaw",.65));space.pitch=float(view.get("pitch",.42));space.update_camera()
func on_phase(_phase:String)->void:
	if not player:return
	previous.disabled=player.current==0 and player.phase not in ["typing","playing"];next.disabled=player.phase=="complete"
func on_state(value:Dictionary)->void:
	if value.is_empty():return
	if active:current_beat=player.beats[player.current]
	var target:String=value.scene
	if scene_id!=target:
		scene_id=target;space.configure(scenes[target]);paper.configure(scenes[target])
	var layout:String=current_beat.get("display_layout",scenes[target].get("layout","dual")) if active else scenes[target].get("layout","dual")
	space.visible=layout in ["dual","space"];model_column.visible=space.visible
	paper_column.visible=layout!="space"
	var focus:Array=current_beat.get("focus",[])
	space.update_state(value,focus);paper.update_state(value,focus)
func handle_key(event:InputEventKey)->void:player.handle_key(event)
func close_player()->void:
	save_progress();player.close(false);active=false;source_overlay.hide();source_buttons.show();copy.deselect()

func exit_lesson()->void:
	if not active:return
	close_player()
	if lesson_return=="points-list":
		hide();r.chapter_lessons.resume()
		return
	if lesson_return=="line-list":
		hide();r.line_workspace.enter()
		return
	if lesson_return=="plane-list":
		hide();r.plane_questions.enter()
		return
	if lesson_return=="lessons":show_tasks()
	else:observe()
func leave_to_map()->void:
	if active:return
	remember_observe();hide();source_overlay.hide();r.map_active=false;r.show_knowledge_map();r.knowledge_map.mark_current(chapter.id)
func show_source(kind:String)->void:
	if not r.developer_mode:return
	var path:String=current_task.get("source_image",course.get("source_image","")) if kind=="question" else current_task.get("answer_image",course.get("answer_image",""))
	if mode=="observe" or path.is_empty():
		for item in course.observations:
			if item.id!=observation_id:continue
			var sources:Array=item.get("source_questions",[])
			if not sources.is_empty():path=course.get("sources",{}).get(sources[0],{}).get("question_image" if kind=="question" else "answer_image","")
	if path.is_empty():return
	var texture=load("res://"+path)
	if texture:
		source_texture.texture=texture;source_view.reset_content(texture.get_size(),"contain");source_overlay.show()
func _process(delta:float)->void:
	if not visible:return
	paper.advance_pulse(delta)

func needs_continuous_frames()->bool:
	return is_visible_in_tree() and stage.visible and (
		space.dragging or paper.dragging or paper.moving_marker or player.phase in ["typing","playing"]
	)

func _notification(what:int)->void:
	if what==NOTIFICATION_APPLICATION_FOCUS_OUT and is_node_ready():
		space.dragging=false
		paper.dragging=false
		paper.moving_marker=false
