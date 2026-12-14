extends RefCounted
# Project-specific desktop roles, shared by navigation and teaching text.
const BODY := 18
const CAPTION := 16
const TITLE := 24
const CONCLUSION := 20
const GAP := 12
const TEXT := Color("f0eee7")
const MUTED := Color("b2b8b9")
const EMPHASIS := Color("ffc477")
const PAPER := Color("e8e6dc")
const BACKGROUND := Color("191e23")
const SURFACE := Color("242b31")
const BORDER := Color("3e464c")
const MODEL := Color("20282e")

static func navigation_icon(button:Button,key:String) -> void:
	button.icon=load("res://assets/icons/"+key+".svg")
	button.expand_icon=false
	button.add_theme_constant_override("h_separation",8)
	if key in ["map","observe","lessons","concept"]:
		button.custom_minimum_size.x = 100
		for role in ["normal","hover","pressed","hover_pressed"]:
			var chosen: bool = role in ["pressed","hover_pressed"]
			var box := card("30383d" if role in ["hover","hover_pressed"] else "242b31","ffc477",0,0)
			box.border_width_bottom = 3 if chosen and key != "map" else 0
			box.content_margin_left = 12
			box.content_margin_right = 12
			box.content_margin_bottom = 3
			button.add_theme_stylebox_override(role,box)
			var color: Color = EMPHASIS if chosen else (TEXT if role == "hover" else MUTED)
			var suffix: String = "" if role == "normal" else "_"+role
			button.add_theme_color_override("font"+suffix+"_color",color)
			button.add_theme_color_override("icon"+suffix+"_color",color)
		button.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND

static func mark_current(button: Button) -> void:
	if button.has_theme_stylebox_override("pressed"):return
	var selected := card("44392e","ffc477",7,1)
	selected.content_margin_left = 12
	selected.content_margin_right = 12
	button.add_theme_stylebox_override("pressed",selected)
	button.add_theme_stylebox_override("hover_pressed",selected)
	button.add_theme_color_override("font_pressed_color",EMPHASIS)
	button.add_theme_color_override("font_hover_pressed_color",EMPHASIS)

const BOOK_COLOR := Color("73dfcf")
const EXAM_COLOR := Color("ffc477")
const BOOK := preload("res://assets/icons/concept.svg")
const EXAM := preload("res://assets/icons/lessons.svg")

static func legend_item(row: HBoxContainer, sample: Control, text: String) -> void:
	var item := HBoxContainer.new()
	item.add_theme_constant_override("separation", 8)
	item.add_child(sample)
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", CAPTION)
	label.add_theme_color_override("font_color", TEXT)
	item.add_child(label)
	row.add_child(item)

static func task_legend() -> VBoxContainer:
	var box := VBoxContainer.new()
	var row := HBoxContainer.new()
	row.name = "TaskLegend"
	row.custom_minimum_size.y = 32
	row.add_theme_constant_override("separation", 28)
	box.add_child(row)
	for book in [false, true]:
		var icon := TextureRect.new()
		icon.texture = BOOK if book else EXAM
		icon.modulate = BOOK_COLOR if book else EXAM_COLOR
		icon.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
		legend_item(row, icon, "练习册题目" if book else "真题")
	return box

static func task_list(column: VBoxContainer) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(scroll)
	var list := VBoxContainer.new()
	list.add_theme_constant_override("separation",9)
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list)
	return list

static func task_entry(button: Button) -> void:
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	var first := button.text.strip_edges().left(1)
	var book := first.is_valid_int() or (not first.is_empty() and "０１２３４５６７８９".contains(first))
	button.icon = BOOK if book else EXAM
	var tint := BOOK_COLOR if book else EXAM_COLOR
	for state in ["normal", "hover", "pressed"]:
		button.add_theme_color_override("icon_" + state + "_color", tint)
		var bg := "203236" if book else "302d29"
		var style := card(bg, "365155" if book else "51473a", 7)
		if state != "normal":
			style.bg_color = style.bg_color.lightened(0.09 if state == "hover" else 0.16)
			style.border_color = tint
		style.content_margin_left = 16
		style.content_margin_right = 16
		button.add_theme_stylebox_override(state, style)
	button.add_theme_constant_override("h_separation", 14)
	button.custom_minimum_size.y = 54
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

static func projection_controls(parent: Control) -> VBoxContainer:
	var rail:=VBoxContainer.new()
	parent.add_child(rail)
	rail.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	rail.grow_horizontal=Control.GROW_DIRECTION_BEGIN
	rail.grow_vertical=Control.GROW_DIRECTION_BOTH
	rail.offset_left=-12
	rail.offset_right=-12
	rail.add_theme_constant_override("separation",8)
	rail.mouse_filter=Control.MOUSE_FILTER_IGNORE
	return rail

static func view_button(button: Button, key: String) -> void:
	button.toggle_mode=true
	button.custom_minimum_size=Vector2(100,50)
	button.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	button.add_theme_font_size_override("font_size",20)
	if key!="free":navigation_icon(button,"view-"+key)
	var colors := {
		"normal":["242b31","3e464c"], "hover":["343d43","667378"],
		"pressed":["44392e","bf9866"], "hover_pressed":["504132","ffc477"],
		"disabled":["242b31","3e464c"]
	}
	for role in colors:
		var box:=card(colors[role][0],colors[role][1],6)
		box.content_margin_left=9
		box.content_margin_right=9
		box.content_margin_top=5
		box.content_margin_bottom=5
		button.add_theme_stylebox_override(role,box)
	button.add_theme_stylebox_override("focus",card("00000000","ffc477",6,2))
	button.add_theme_color_override("font_pressed_color",EMPHASIS)
	button.add_theme_color_override("font_hover_pressed_color",EMPHASIS)

static func model_backdrop(parent: Control) -> void:
	var gradient := Gradient.new()
	gradient.colors=PackedColorArray([Color("36444b"),MODEL])
	var texture := GradientTexture2D.new()
	texture.gradient=gradient
	texture.fill=GradientTexture2D.FILL_RADIAL
	texture.fill_from=Vector2(.5,.55)
	texture.fill_to=Vector2(1.06,.55)
	var backdrop := TextureRect.new()
	backdrop.texture=texture
	backdrop.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	backdrop.mouse_filter=Control.MOUSE_FILTER_IGNORE
	backdrop.show_behind_parent=true
	parent.add_child(backdrop)
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

static func pane_heading(title: String, hint: String, paper: bool) -> PanelContainer:
	var panel := PanelContainer.new()
	var surface := card("e8e6dc" if paper else "20282e","3e464c",7,0)
	surface.corner_radius_bottom_left=0
	surface.corner_radius_bottom_right=0
	surface.content_margin_left=15
	surface.content_margin_right=15
	surface.content_margin_top=7
	surface.content_margin_bottom=3
	panel.add_theme_stylebox_override("panel",surface)
	var row := HBoxContainer.new()
	row.name="Row"
	panel.add_child(row)
	var icon := TextureRect.new()
	icon.texture=preload("res://assets/icons/lessons.svg") if paper else preload("res://assets/icons/view-front.svg")
	icon.stretch_mode=TextureRect.STRETCH_KEEP_CENTERED
	if paper:icon.modulate=Color("485e62")
	row.add_child(icon)
	var heading := Label.new()
	heading.name="Heading"
	heading.text=title
	heading.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	heading.add_theme_font_size_override("font_size",16)
	heading.add_theme_color_override("font_color",Color("344751") if paper else TEXT)
	row.add_child(heading)
	var note := Label.new()
	note.name="Hint"
	note.text=hint
	note.add_theme_font_size_override("font_size",14)
	note.add_theme_color_override("font_color",Color("596969") if paper else MUTED)
	row.add_child(note)
	return panel

static func card(background: String, border: String, radius := 8, width := 1) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(background)
	style.border_color = Color(border)
	style.set_border_width_all(width)
	style.set_corner_radius_all(radius)
	return style

static func make_theme() -> Theme:
	var t := Theme.new()
	t.default_font = load("res://assets/fonts/msyh.ttc")
	t.default_font_size = BODY
	t.set_stylebox("panel", "Panel", card("e8e6dc", "3e464c", 7, 1))
	var normal := card("242b31", "3e464c", 7, 1)
	normal.content_margin_left = 16
	normal.content_margin_right = 16
	normal.content_margin_top = 10
	normal.content_margin_bottom = 10
	t.set_stylebox("normal", "Button", normal)
	var hover := normal.duplicate()
	hover.bg_color = Color("343d43")
	t.set_stylebox("hover", "Button", hover)
	var pressed := normal.duplicate()
	pressed.bg_color = Color("44392e")
	pressed.border_color = EMPHASIS
	t.set_stylebox("pressed", "Button", pressed)
	var off := normal.duplicate()
	off.bg_color = BACKGROUND
	t.set_stylebox("disabled", "Button", off)
	t.set_color("font_color", "Label", TEXT)
	t.set_color("font_color","Button",TEXT)
	var input := card("242b31","536168",7,1)
	input.content_margin_left = 10
	input.content_margin_right = 10
	input.content_margin_top = 8
	input.content_margin_bottom = 8
	t.set_stylebox("normal","LineEdit",input)
	t.set_stylebox("read_only","LineEdit",input)
	t.set_stylebox("focus","LineEdit",card("00000000","ffc477",7,2))
	t.set_color("font_color","LineEdit",TEXT)
	t.set_color("font_placeholder_color","LineEdit",MUTED)
	t.set_color("caret_color","LineEdit",EMPHASIS)
	t.set_color("font_color", "CheckBox", TEXT)
	t.set_color("font_disabled_color", "Button", MUTED.darkened(0.3))
	t.set_constant("separation", "VBoxContainer", GAP)
	t.set_constant("separation", "HBoxContainer", GAP)
	return t

static func teaching_navigation(button: Button) -> void:
	for role in ["normal","hover","pressed","disabled"]:
		var color: String = {"normal":"44392e","hover":"574737","pressed":"382e24","disabled":"242b31"}[role]
		var style := card(color,"584a3a" if role != "disabled" else "3e464c",6,1)
		style.content_margin_left = 14
		style.content_margin_right = 14
		style.content_margin_top = 8
		style.content_margin_bottom = 8
		button.add_theme_stylebox_override(role,style)
	for role in ["font_color","font_hover_color","font_pressed_color"]:
		button.add_theme_color_override(role,EMPHASIS)
	button.add_theme_color_override("font_disabled_color",Color("858b8c"))
