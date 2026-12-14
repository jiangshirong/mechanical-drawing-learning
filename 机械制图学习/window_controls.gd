extends Control

const MIN_SIZE := Vector2i(1060, 720)
const BORDER := 8
const CORNER := 16
const BAR := 22
const UI = preload("res://ui_style.gd")

var maximize: Button
var handles: Array[Control] = []
var saved_rect := Rect2i()
var expanded := false
var direction := Vector2i.ZERO
var initial_rect := Rect2i()
var initial_mouse := Vector2i.ZERO

func _ready() -> void:
	name = "WindowControls"
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	var win := get_window()
	win.min_size = MIN_SIZE
	var strip := HBoxContainer.new()
	strip.name = "TitleBar"
	add_child(strip)
	strip.set_anchors_and_offsets_preset(PRESET_TOP_WIDE)
	strip.offset_bottom = BAR
	strip.add_theme_constant_override("separation", 0)
	var drag := Control.new()
	drag.name = "Move"
	drag.size_flags_horizontal = SIZE_EXPAND_FILL
	strip.add_child(drag)
	drag.gui_input.connect(_title_input)
	for action in ["Minimize", "Maximize", "Close"]:
		var b := Button.new()
		b.name = action
		b.custom_minimum_size = Vector2(44, BAR)
		b.focus_mode = FOCUS_NONE
		b.tooltip_text = {"Minimize":"最小化", "Maximize":"最大化", "Close":"关闭"}[action]
		for state in ["normal","hover","pressed"]:
			var style := StyleBoxFlat.new()
			style.bg_color = Color.TRANSPARENT if state=="normal" else (Color("b43639") if action=="Close" else UI.BORDER)
			b.add_theme_stylebox_override(state, style)
		b.draw.connect(_draw_icon.bind(b))
		strip.add_child(b)
		match action:
			"Minimize": b.pressed.connect(func(): win.mode = Window.MODE_MINIMIZED)
			"Maximize":
				maximize = b
				b.pressed.connect(toggle_maximized)
			"Close": b.pressed.connect(func(): get_tree().root.propagate_notification(NOTIFICATION_WM_CLOSE_REQUEST))
	for y in range(-1, 2):
		for x in range(-1, 2):
			var d := Vector2i(x, y)
			if d != Vector2i.ZERO:
				_add_handle(d)
	win.focus_exited.connect(_stop_resize)
	win.size_changed.connect(_sync_mode)
	_sync_mode()

func _draw_icon(b: Button) -> void:
	var c := (b.size * 0.5).floor()
	var ink := Color("e5edf2")
	match b.name:
		"Minimize":
			b.draw_line(c+Vector2(-5,2), c+Vector2(5,2), ink, 1.5)
		"Maximize":
			if expanded:
				b.draw_polyline(PackedVector2Array([c+Vector2(-2,-3),c+Vector2(-2,-6),c+Vector2(6,-6),c+Vector2(6,2),c+Vector2(3,2)]),ink,1.4)
				b.draw_rect(Rect2(c+Vector2(-5,-3), Vector2(8,8)),ink,false,1.4)
			else:
				b.draw_rect(Rect2(c-Vector2(5,5), Vector2(10,10)),ink,false,1.4)
		"Close":
			for s in [-1,1]:
				b.draw_line(c+Vector2(-5,s*5), c+Vector2(5,-s*5),ink,1.4,true)

func _title_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_LEFT and event.pressed:
		if event.double_click:
			toggle_maximized()
		elif not expanded:
			get_window().start_drag()

func _work_area() -> Rect2i:
	return DisplayServer.screen_get_usable_rect(get_window().current_screen)

func _sync_mode() -> void:
	var win := get_window()
	if win.mode == Window.MODE_MINIMIZED:
		return
	var actual := Rect2i(win.position,win.size)
	expanded = win.mode != Window.MODE_WINDOWED or actual == _work_area()
	maximize.tooltip_text = "还原" if expanded else "最大化"
	maximize.queue_redraw()
	for h in handles:
		h.visible = not expanded
	if expanded:
		_stop_resize()

func _maximize_window() -> void:
	# Exact monitor-sized manual resizing can enter exclusive fullscreen on Windows.
	# Let the engine save the native restore rect and manage the display mode.
	get_window().mode = Window.MODE_MAXIMIZED

func toggle_maximized() -> void:
	var win := get_window()
	_stop_resize()
	if expanded or win.mode != Window.MODE_WINDOWED:
		var area := _work_area()
		if win.mode != Window.MODE_WINDOWED:
			win.mode = Window.MODE_WINDOWED
		if not saved_rect.has_area() or saved_rect == area:
			var target := Vector2i(Vector2(area.size)*0.82).max(MIN_SIZE)
			saved_rect = Rect2i(area.position+(area.size-target)/2, target)
		if win.size != saved_rect.size:
			win.size = saved_rect.size
		if win.position != saved_rect.position:
			win.position = saved_rect.position
	else:
		saved_rect = Rect2i(win.position, win.size)
		_maximize_window()
	_sync_mode()

func _add_handle(d: Vector2i) -> void:
	var h := Control.new()
	h.name = "Resize_%d_%d" % [d.x,d.y]
	add_child(h)
	handles.append(h)
	var corner := d.x != 0 and d.y != 0
	var thickness := CORNER if corner else BORDER
	var top := 6 if d.y < 0 and not corner else thickness
	h.anchor_left = 1 if d.x > 0 else 0
	h.anchor_right = 0 if d.x < 0 else 1
	h.anchor_top = 1 if d.y > 0 else 0
	h.anchor_bottom = 0 if d.y < 0 else 1
	h.offset_left = CORNER if d.x == 0 else (-thickness if d.x > 0 else 0)
	h.offset_right = -CORNER if d.x == 0 else (thickness if d.x < 0 else 0)
	h.offset_top = CORNER if d.y == 0 else (-thickness if d.y > 0 else 0)
	h.offset_bottom = -CORNER if d.y == 0 else (top if d.y < 0 else 0)
	if corner:
		h.mouse_default_cursor_shape = CURSOR_FDIAGSIZE if d.x==d.y else CURSOR_BDIAGSIZE
	else:
		h.mouse_default_cursor_shape = CURSOR_HSIZE if d.x!=0 else CURSOR_VSIZE
	h.gui_input.connect(_handle_input.bind(d, h))

func _handle_input(event: InputEvent, d: Vector2i, handle: Control) -> void:
	if expanded or not event is InputEventMouseButton or event.button_index != MOUSE_BUTTON_LEFT or not event.pressed:
		return
	var win := get_window()
	direction = d
	initial_rect = Rect2i(win.position,win.size)
	initial_mouse = win.position + Vector2i(handle.get_global_transform_with_canvas() * event.position)
	accept_event()

func _stop_resize() -> void:
	direction = Vector2i.ZERO

func _input(event: InputEvent) -> void:
	if direction == Vector2i.ZERO:
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed:
		_stop_resize()
		# Let the GUI release its original mouse capture.
	elif event is InputEventMouseMotion:
		if not (event.button_mask & MOUSE_BUTTON_MASK_LEFT):
			_stop_resize()
			return
		var win := get_window()
		var shift := win.position + Vector2i(event.position) - initial_mouse
		var target := (initial_rect.size + shift * direction).max(MIN_SIZE)
		var pos := initial_rect.position
		if direction.x < 0: pos.x = initial_rect.end.x - target.x
		if direction.y < 0: pos.y = initial_rect.end.y - target.y
		if target != win.size: win.size = target
		if pos != win.position: win.position = pos
		get_viewport().set_input_as_handled()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_stop_resize()
