extends MarginContainer
const UI = preload("res://ui_style.gd")
var r
var config:Dictionary
var current_task:=0
var lesson_buttons:Array[Button]=[]
func _ready()->void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left","right","top","bottom"]:add_theme_constant_override("margin_"+side,22)
	var column:=VBoxContainer.new();add_child(column)
	column.add_child(r.lesson_navigation(observe,func():r.plane_demo.enter()))
	column.add_child(UI.task_legend())
	var list:=UI.task_list(column)
	for i in range(config.tasks.size()):
		var button:Button=r.btn(config.tasks[i].title,start_lesson.bind(i));button.name="PlaneLesson_"+config.tasks[i].id;button.focus_mode=Control.FOCUS_NONE
		UI.task_entry(button);list.add_child(button);lesson_buttons.append(button)
	var supplemental:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://模型/plane_extra_questions.json"))
	for task in supplemental.tasks:
		var entry:Button=r.btn(task.title,start_supplemental.bind(task.id))
		entry.name="PlaneLesson_"+task.id;entry.alignment=HORIZONTAL_ALIGNMENT_LEFT;entry.focus_mode=Control.FOCUS_NONE
		UI.task_entry(entry);list.add_child(entry);lesson_buttons.append(entry)
	hide()
func start_supplemental(task_id:String)->void:
	if r.presentation_active() or not is_visible_in_tree():return
	r.course_workspace.open_supplemental_task(task_id)
func enter()->void:
	if r.presentation_active() or r.map_active or r.data.id!="plane":return
	r.hide_source();r.free_shell.hide();show();r.observer.interaction_enabled=false;r.paper.picking_enabled=false
	var saved:String=r.states.get("plane",{}).get("question_task_id",config.tasks[0].id)
	for i in range(config.tasks.size()):
		if config.tasks[i].id==saved:current_task=i
func start_lesson(i:int)->void:
	if r.presentation_active() or not visible:return
	current_task=i;r.schedule_save();r.plane_solution.enter(config.tasks[i])
func observe()->void:
	hide();r.free_shell.show();r.observer.interaction_enabled=true;r.paper.picking_enabled=true;r.observer.request_render()
