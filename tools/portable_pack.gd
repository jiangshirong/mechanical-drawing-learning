extends SceneTree
func _init():
	var args = OS.get_cmdline_user_args()
	var pack = PCKPacker.new()
	var result = pack.pck_start(args[1])
	for name in ["project.godot", "boot.gd", ".godot/global_script_class_cache.cfg", "course.zip", "Godot-LICENSE.txt"]:
		if result == OK:
			result = pack.add_file("res://" + name, args[0].path_join(name))
	if result == OK:
		result = pack.flush()
	var icon = Image.new()
	if result == OK:
		result = icon.load_svg_from_string(FileAccess.get_file_as_string(args[2]), 8.0)
	if result == OK:
		result = icon.save_png(args[0].path_join("icon.png"))
	quit(result)
