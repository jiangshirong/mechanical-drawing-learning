extends SceneTree

func _init():
	var args = OS.get_cmdline_user_args()
	var pack = PCKPacker.new()
	var result = pack.pck_start(args[1])
	for name in ["project.godot", "boot.gd", ".godot/global_script_class_cache.cfg"]:
		if result == OK:
			result = pack.add_file("res://" + name, args[0].path_join(name))
	if result == OK:
		result = pack.flush()
	if result == OK:
		var f = FileAccess.open(args[2], FileAccess.WRITE)
		if f == null:
			quit(1)
			return
		f.store_string(Engine.get_license_text()+"\n\n"+JSON.stringify(Engine.get_copyright_info(),"\t")+"\n"+JSON.stringify(Engine.get_license_info(),"\t"))
		f.close()
	quit(result)
