extends CanvasLayer

const UI = preload("res://ui_style.gd")
signal availability_changed
var latest := 0
var checking := false
var versions := Label.new()
var close_button := Button.new()
var status := Label.new()
var update := Button.new()
var restarting := false

func _ready() -> void:
	name = "Updates"
	hide()
	var shade := ColorRect.new()
	shade.theme = get_parent().theme if get_parent().theme else UI.make_theme()
	shade.color = Color("080e14c9")
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	shade.gui_input.connect(func(event):
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			hide())
	var center := CenterContainer.new()
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.add_child(center)
	var panel := PanelContainer.new()
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	var box := UI.card("242b31", "465259", 14)
	box.set_content_margin_all(30)
	panel.add_theme_stylebox_override("panel", box)
	center.add_child(panel)
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 590
	column.add_theme_constant_override("separation", 20)
	panel.add_child(column)
	var header := HBoxContainer.new()
	column.add_child(header)
	var title := Label.new()
	title.text = "版本更新"
	title.add_theme_font_size_override("font_size", UI.TITLE)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	versions.add_theme_font_size_override("font_size", UI.CAPTION)
	versions.add_theme_color_override("font_color", UI.MUTED)
	header.add_child(versions)
	column.add_child(HSeparator.new())
	var copy := Label.new()
	copy.text = "点击“更新”下载增量包，下载完成后点击“重启”应用更新。"
	copy.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	copy.add_theme_constant_override("line_spacing", 5)
	column.add_child(copy)
	column.add_child(HSeparator.new())
	var footer := HBoxContainer.new()
	column.add_child(footer)
	status.add_theme_font_size_override("font_size", UI.CAPTION)
	status.add_theme_color_override("font_color", UI.MUTED)
	status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	footer.add_child(status)
	close_button.text = "关闭"
	close_button.name = "CloseUpdates"
	close_button.pressed.connect(hide)
	footer.add_child(close_button)
	update.text = "更新"
	update.custom_minimum_size.x = 106
	update.name = "Update"
	for state in ["normal","hover","pressed"]:
		var style := UI.card({"normal":"ffc477","hover":"ffda9e","pressed":"e9a951"}[state],"ffc477",7,0)
		style.set_content_margin_all(10)
		style.content_margin_left = 18
		style.content_margin_right = 18
		update.add_theme_stylebox_override(state,style)
		update.add_theme_color_override("font_color" if state == "normal" else "font_"+state+"_color", UI.BACKGROUND)
	update.add_theme_color_override("font_focus_color", UI.BACKGROUND)
	update.pressed.connect(_update_or_restart)
	OssUpdate.status_changed.connect(_refresh_action)
	footer.add_child(update)
	for button in [close_button,update]:
		button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		button.focus_neighbor_top = button.get_path_to(button)
		button.focus_neighbor_bottom = button.get_path_to(button)
		var other := update if button == close_button else close_button
		button.focus_next = button.get_path_to(other)
		button.focus_previous = button.focus_next

	if not OssUpdate.base.is_empty():
		_check_latest()

func _refresh_action() -> void:
	status.text = "" if OssUpdate.pending else OssUpdate.status
	update.text = "重启" if OssUpdate.pending else "更新"
	update.disabled = restarting or OssUpdate.busy

func _update_or_restart() -> void:
	if restarting or OssUpdate.busy:
		return
	if not OssUpdate.pending:
		OssUpdate.check()
		return
	restarting = true
	_refresh_action()
	OS.set_restart_on_exit(true)
	# Same close notification as the window controls, including draft saves.
	get_tree().root.propagate_notification(NOTIFICATION_WM_CLOSE_REQUEST)
	get_tree().quit()

func _check_latest() -> void:
	# Keep the initial check independent from the explicit download request.
	checking = true
	var probe := HTTPRequest.new()
	add_child(probe)
	probe.timeout = 12
	probe.body_size_limit = 8192
	probe.max_redirects = 0
	probe.accept_gzip = false
	var url := OssUpdate.URL + OssUpdate.base + "/latest.json"
	if probe.request(url, ["Cache-Control: no-cache"]) == OK:
		var result: Array = await probe.request_completed
		if result[0] == HTTPRequest.RESULT_SUCCESS and result[1] == 200:
			var info := OssUpdate.verify_manifest(result[3].get_string_from_utf8())
			latest = info.get("version", 0)
	probe.queue_free()
	checking = false
	availability_changed.emit()

func present() -> void:
	if latest <= OssUpdate.current:
		return
	versions.text = "V1.0.%d  →  V1.0.%d" % [OssUpdate.current, latest]
	_refresh_action()
	show()
	close_button.grab_focus()

func _input(event: InputEvent) -> void:
	if visible and event.is_action_pressed("ui_cancel"):
		hide()
		get_viewport().set_input_as_handled()
