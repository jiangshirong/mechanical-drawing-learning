extends RefCounted
var root
var chrome
var win
var failed := 0
var count := 0

func frames(n:=3):
	for i in n: await root.get_tree().process_frame

func check(value: bool, message:String):
	count+=1
	if not value:
		failed+=1
		print("FAIL ",message," ",win.position," ",win.size)

func mouse(p:Vector2, pressed:bool, double:=false):
	var e:=InputEventMouseButton.new()
	e.button_index=MOUSE_BUTTON_LEFT
	e.position=p
	e.pressed=pressed
	e.double_click=double
	e.button_mask=MOUSE_BUTTON_MASK_LEFT if pressed else 0
	root.get_viewport().push_input(e,true)
	await frames(2)

func move(p:Vector2):
	var e:=InputEventMouseMotion.new()
	e.position=p
	e.button_mask=MOUSE_BUTTON_MASK_LEFT
	root.get_viewport().push_input(e,true)
	await frames(3)

func click(p:Vector2, double:=false):
	await mouse(p,true,double)
	await mouse(p,false)
	await frames()

func capture(label:String):
	RenderingServer.force_draw()
	root.get_viewport().get_texture().get_image().save_png("user://"+label+".png")

func run(main):
	root=main
	chrome=root.get_node("WindowControls")
	win=root.get_window()
	await frames(6)
	check(win.position.x<0 and DisplayServer.window_get_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS),"offscreen")
	var start:=Rect2i(-6000,-6000,1240,800)
	win.position=start.position
	win.size=start.size
	await frames(6)
	check(chrome.handles.size()==8,"8 handles")
	for h in chrome.handles:
		var parts=h.name.split("_")
		var d:=Vector2i(int(parts[1]),int(parts[2]))
		var p:Vector2=h.get_global_rect().get_center()
		check(h.visible and h.mouse_default_cursor_shape!=Control.CURSOR_ARROW,h.name+" cursor")
		await mouse(p,true)
		check(chrome.direction==d,h.name+" press")
		var offset:=Vector2i(35,26)*d
		await move(p+Vector2(offset))
		var pos:=start.position+offset.min(Vector2i.ZERO)
		check(win.position==pos and win.size==start.size+offset.abs(),h.name+" outward")
		await move(p+Vector2(offset*2-(pos-start.position)))
		check(win.position==pos*2-start.position and win.size==start.size+offset.abs()*2,h.name+" outward again")
		await move(p+Vector2(start.position-win.position))
		check(win.position==start.position and win.size==start.size,h.name+" return")
		await mouse(p,false)
		check(chrome.direction==Vector2i.ZERO,h.name+" release")
	var top_left:=Vector2(3,3)
	await mouse(top_left,true)
	await move(top_left+Vector2(450,350))
	check(win.size==Vector2i(1060,720) and win.position+win.size==start.end,"minimum size and fixed opposite corner")
	await mouse(top_left,false)
	capture("minimum")
	var before:=Rect2i(win.position,win.size)
	var button=chrome.maximize
	await click(button.get_global_rect().get_center())
	check(chrome.expanded and button.tooltip_text=="还原","restore visible")
	check(Rect2i(win.position,win.size)==chrome._work_area(),"work area")
	check(chrome.handles.all(func(h):return not h.visible),"no edge interception when maximized")
	capture("maximized")
	await click(button.get_global_rect().get_center())
	check(not chrome.expanded and button.tooltip_text=="最大化","maximize visible")
	check(before==Rect2i(win.position,win.size),"restore position and size")
	await click(Vector2(120,13),true)
	check(chrome.expanded,"double click maximize")
	await click(Vector2(120,13),true)
	check(not chrome.expanded and before==Rect2i(win.position,win.size),"double click restore")
	print("WINDOW_QA ",count," FAILED ",failed)
