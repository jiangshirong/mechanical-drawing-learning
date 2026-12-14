extends MarginContainer
signal example_requested(id: String)
const UI = preload("res://ui_style.gd")
const Canvas = preload("res://knowledge_map_canvas.gd")
const PanZoom = preload("res://pan_zoom.gd")
var graph: Dictionary = {}
var canvas
var view
var buttons: Dictionary = {}
var nodes_by_id: Dictionary = {}
var current_example := ""
var hovered_id := ""
var pressed_id := ""
var styles: Dictionary = {}
var headings: Array[Label] = []
var text_ratio := 0.0

func _ready() -> void:
	name = "KnowledgeMap"
	if OssUpdate.current > 0:
		DisplayServer.window_set_title("机械制图学习 · 投影与补视图 · V1.0.%d" % OssUpdate.current)
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]: add_theme_constant_override("margin_" + side, 22)
	graph = JSON.parse_string(FileAccess.get_file_as_string("res://assets/knowledge_map.json"))
	styles = {"normal":UI.card("29424a","587b85"), "hover":UI.card("36565f","99bcc3",8,2), "pressed":UI.card("44392e","ffc477",8,2), "current":UI.card("38312a","ffc477",8,2)}
	var column := VBoxContainer.new()
	add_child(column)
	var header := HBoxContainer.new()
	column.add_child(header)
	var updates := preload("res://update_panel.gd").new()
	add_child(updates)
	var open := Button.new()
	open.name = "ShowUpdates"
	open.text = "版本更新"
	open.hide()
	updates.availability_changed.connect(func():
		open.visible = updates.latest > OssUpdate.current)

	open.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	open.pressed.connect(updates.present)
	header.add_child(open)
	var space := Control.new()
	space.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(space)
	header.add_theme_constant_override("separation", 26)
	for kind in ["前置知识", "推荐顺序"]:
		var sample := Control.new()
		sample.custom_minimum_size = Vector2(38, 20)
		sample.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sample.draw.connect(draw_sample.bind(sample, kind))
		UI.legend_item(header, sample, kind)
	view = PanZoom.new()
	view.name = "MapView"
	view.size_flags_vertical = Control.SIZE_EXPAND_FILL
	view.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_child(view)
	canvas = Canvas.new()
	view.attach(canvas, Vector2(graph.extent[0],graph.extent[1]), "contain")
	view.resized.connect(view.fit_content)
	view.content_clicked.connect(on_content_click)
	view.pointer_updated.connect(on_pointer)
	for module in graph.groups:
		var heading := Label.new()
		heading.text = module.title
		heading.position = Vector2(module.rect[0]+13,module.rect[1])
		heading.size = Vector2(170, module.rect[3])
		headings.append(heading)
		heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		heading.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		heading.mouse_filter = Control.MOUSE_FILTER_IGNORE
		heading.add_theme_font_size_override("font_size", UI.BODY)
		heading.add_theme_color_override("font_color", Color("c4d5da"))
		canvas.add_child(heading)
	for item in graph.nodes:
		nodes_by_id[item.id] = item
		var entry := Button.new()
		entry.name = "Map_" + str(item.id)
		entry.focus_mode = Control.FOCUS_NONE
		entry.add_theme_stylebox_override("normal", styles.normal)
		entry.mouse_filter = Control.MOUSE_FILTER_IGNORE
		canvas.add_child(entry)
		buttons[item.id] = entry
		canvas.cards[item.id] = entry
		var caption := Label.new()
		caption.name = "Text"
		caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		caption.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		caption.text = item.title
		caption.mouse_filter = Control.MOUSE_FILTER_IGNORE
		caption.add_theme_font_size_override("font_size", UI.BODY)
		caption.add_theme_color_override("font_color", Color("eff8ff"))
		entry.add_child(caption)
	refresh_feedback()
	canvas.graph = graph
	canvas.resized.connect(canvas.layout_cards)
	canvas.layout_cards()
	view.view_transformed.connect(size_text)
	size_text(canvas.scale.x)

# Lay out glyphs at the actual display size instead of stretching cached text.
func size_text(ratio: float) -> void:
	if is_equal_approx(text_ratio,ratio):
		for entry in buttons.values():
			entry.get_node("Text").position = (entry.global_position.round() - entry.global_position) / ratio
		return
	text_ratio = ratio
	var factor := clampf(ratio, 0.7, 2.5)
	var body := roundi(UI.BODY * factor)
	for heading in headings:
		heading.add_theme_font_size_override("font_size", body)
		heading.scale = Vector2.ONE / factor
		heading.size = Vector2(170,96) * factor
	for entry in buttons.values():
		var contents: Label = entry.get_node("Text")
		contents.add_theme_font_size_override("font_size", body)
		contents.scale = Vector2.ONE / factor
		contents.size = (entry.size * factor).round()
		contents.position = (entry.global_position.round() - entry.global_position) / ratio

func hit_node(point: Vector2) -> String:
	for id in buttons:
		if canvas.cards[id].get_rect().has_point(point): return str(id)
	return ""

func on_content_click(point: Vector2) -> void:
	var id := hit_node(point)
	if not id.is_empty(): example_requested.emit(str(nodes_by_id[id].example))

func on_pointer(point: Vector2, pressed: bool, dragging: bool) -> void:
	var over := "" if dragging else hit_node(point)
	var down := over if pressed else ""
	if over != hovered_id or down != pressed_id:
		hovered_id = over
		pressed_id = down
		refresh_feedback()
	view.mouse_default_cursor_shape = Control.CURSOR_DRAG if dragging else (Control.CURSOR_POINTING_HAND if not over.is_empty() else Control.CURSOR_ARROW)

func refresh_feedback() -> void:
	for id in buttons:
		var role := "current" if str(nodes_by_id[id].example) == current_example else "normal"
		if id == hovered_id: role = "hover"
		if id == pressed_id: role = "pressed"
		buttons[id].set_meta("visual_state", role)
		buttons[id].add_theme_stylebox_override("normal", styles[role])

func mark_current(example_id: String) -> void:
	# 前置关系只用于绘制箭头，所有章节始终开放，含当前章节。
	for card in buttons.values():
		card.disabled = false
	current_example = example_id
	refresh_feedback()

func draw_sample(sample: Control, kind: String) -> void:
	var dashed := kind == "推荐顺序"
	var color := Color("62786f") if dashed else Color("688da2")
	if dashed:
		sample.draw_dashed_line(Vector2(1,10), Vector2(36,10), color, 2, 5)
	else:
		sample.draw_line(Vector2(1,10), Vector2(36,10), color, 2)
	sample.draw_polyline(PackedVector2Array([Vector2(28,5),Vector2(36,10),Vector2(28,15)]), color, 2, true)
