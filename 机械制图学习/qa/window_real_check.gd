extends RefCounted
var root
var win
var chrome

func wait_draw():
	await root.get_tree().create_timer(0.55).timeout
	RenderingServer.force_draw()

func stamp(label):
	print("GEOM ",label," mode=",win.mode," pos=",win.position," size=",win.size," viewport=",root.size," icon=",chrome.maximize.tooltip_text," native=",DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE))
	var f=FileAccess.open("user://"+label+".txt",FileAccess.WRITE)
	f.store_string(str(DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE)))
	f.close()
	await root.get_tree().create_timer(0.35).timeout

func run(main):
	root=main
	win=root.get_window()
	chrome=root.get_node("WindowControls")
	root.show_knowledge_map()
	win.size=Vector2i(1440,900)
	win.position=Vector2i(240,150)
	var inp=load("res://line_practice_check.gd").new()
	inp.r=root
	await wait_draw()
	await stamp("before")
	var event := InputEventMouseMotion.new()
	event.position=chrome.maximize.get_global_rect().get_center()
	root.get_viewport().push_input(event,true)
	await inp.frames(2)
	print("TARGET ",chrome.maximize.get_global_rect()," ",root.get_viewport().gui_get_hovered_control())
	await inp.click(chrome.maximize)
	await wait_draw()
	await stamp("large")
	event.position=chrome.maximize.get_global_rect().get_center()
	root.get_viewport().push_input(event,true)
	await inp.frames(2)
	print("TARGET ",chrome.maximize.get_global_rect()," ",root.get_viewport().gui_get_hovered_control())
	await inp.click(chrome.maximize)
	await wait_draw()
	await stamp("small")
	print("RESTORED ",win.mode==Window.MODE_WINDOWED and win.position==Vector2i(240,150) and win.size==Vector2i(1440,900) and root.size==Vector2(1440,900) and not chrome.expanded and chrome.handles.all(func(h):return h.visible))
