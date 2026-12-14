extends MarginContainer
const UI = preload("res://ui_style.gd")
var r
var chapter_id:=""
var returning:=false
var column:VBoxContainer
var buttons:Array[Button]=[]

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left","right","top","bottom"]:add_theme_constant_override("margin_"+side,22)
	column=VBoxContainer.new();add_child(column);hide()

func enter() -> void:
	if r.presentation_active() or r.map_active:return
	if r.data.id!="points" and not r.data.has("guide"):return
	chapter_id=r.data.id;returning=false
	for child in column.get_children():column.remove_child(child);child.queue_free()
	buttons.clear()
	var row:HBoxContainer=r.lesson_navigation(observe,knowledge if chapter_id=="points" else Callable());column.add_child(row)
	column.add_child(UI.task_legend())
	var list:=UI.task_list(column)
	var button:Button=r.btn("作点 A、B 的三面投影" if chapter_id=="points" else "绘制双孔连接件的全剖视图",start)
	button.name="Lesson_"+chapter_id;button.alignment=HORIZONTAL_ALIGNMENT_LEFT;button.focus_mode=Control.FOCUS_NONE;button.custom_minimum_size.y=58
	UI.task_entry(button);list.add_child(button);buttons.append(button)
	if chapter_id=="points":
		var extra:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://模型/points_questions.json"))
		for task in extra.tasks:
			var entry:Button=r.btn(task.title,start_extra.bind(task.id))
			entry.name="Lesson_"+task.id;entry.alignment=HORIZONTAL_ALIGNMENT_LEFT;entry.focus_mode=Control.FOCUS_NONE;entry.custom_minimum_size.y=58
			UI.task_entry(entry);list.add_child(entry);buttons.append(entry)
	resume()

func resume() -> void:
	if chapter_id!=r.data.id:return
	returning=false;r.hide_source();r.practice.cancel_pending();r.practice.view.cancel_drag();r.practice.save_draft()
	r.practice_shell.hide();r.free_shell.hide()
	r.observer.interaction_enabled=false;r.observer.picking_enabled=false;r.paper.picking_enabled=false
	show()

func start() -> void:
	if r.presentation_active() or not is_visible_in_tree():return
	returning=true;hide()
	if chapter_id=="points":r.points_demo.enter("solution")
	else:r.guide_step_id="";r.guide.enter()

func knowledge() -> void:
	returning=true;hide();r.points_demo.enter("concept")

func start_extra(task_id:String)->void:
	if r.presentation_active() or not is_visible_in_tree():return
	returning=true;hide()
	r.course_workspace.open_supplemental_task(task_id)

func observe() -> void:
	clear();r.points_mode="observe";r.apply_points_mode();r.observer.request_render()

func clear() -> void:
	returning=false;hide()
