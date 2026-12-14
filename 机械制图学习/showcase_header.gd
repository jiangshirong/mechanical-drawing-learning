extends HBoxContainer

const UI = preload("res://ui_style.gd")
const WING := 140
var tools_slot := Control.new()

func _init() -> void:
	add_theme_constant_override("separation", 8)
	custom_minimum_size.y = 46
	var brand := HBoxContainer.new()
	brand.custom_minimum_size.x = WING
	brand.add_theme_constant_override("separation", 9)
	var logo := TextureRect.new()
	logo.texture = preload("res://assets/icons/drafting-mark.svg")
	logo.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	brand.add_child(logo)
	var title := Label.new()
	title.text = "机械制图"
	title.add_theme_font_size_override("font_size", 20)
	brand.add_child(title)
	add_child(brand)
	tools_slot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tools_slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(tools_slot)

func finish(map_button: Button) -> void:
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(spacer)
	map_button.custom_minimum_size.x = WING
	map_button.alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(map_button)

func add_tools(row: HBoxContainer) -> void:
	tools_slot.add_child(row)
	row.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	row.grow_vertical = Control.GROW_DIRECTION_BOTH

func _draw() -> void:
	var left := -global_position.x
	var width := get_viewport_rect().size.x
	draw_rect(Rect2(left, -22, width, size.y + 22), UI.SURFACE)
	draw_line(Vector2(left, size.y), Vector2(left + width, size.y), UI.BORDER, 1)
