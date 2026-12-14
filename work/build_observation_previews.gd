extends SceneTree
## Run with Godot --path 机械制图学习 --script ../work/build_observation_previews.gd.
## Render the authored observation state with the same camera and drawing as the course.
const OUTPUT := "res://assets/observation_previews/"
const TILE := Vector2i(96, 72)

func _initialize() -> void:
	call_deferred("build")

func build() -> void:
	root.size = Vector2i(640, 480)
	var registry: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://模型/course_registry.json"))
	var error := DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT))
	if error != OK:
		quit(1)
		return
	for chapter in registry.chapters.values():
		if chapter.legacy: continue
		var course: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://" + chapter.course))
		for item in course.observations:
			var scene: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://" + course.scenes[item.state.scene]))
			var sheet: bool = scene.get("layout", "dual") == "paper"
			var canvas = load("res://course_canvas.gd" if sheet else "res://course_space.gd").new()
			root.add_child(canvas)
			canvas.size = Vector2(640, 480)
			canvas.configure(scene)
			canvas.update_state(item.state, [])
			if not sheet:
				canvas.viewport.transparent_bg = true
				canvas.request_render()
			await process_frame
			await RenderingServer.frame_post_draw
			var img: Image = root.get_texture().get_image() if sheet else canvas.viewport.get_texture().get_image()
			var bounds := img.get_used_rect()
			if bounds.has_area():
				img = img.get_region(bounds)
			var factor := minf(float(TILE.x) / img.get_width(), float(TILE.y) / img.get_height())
			img.resize(maxi(1, roundi(img.get_width() * factor)), maxi(1, roundi(img.get_height() * factor)), Image.INTERPOLATE_LANCZOS)
			img.convert(Image.FORMAT_RGBA8)
			var tile := Image.create_empty(TILE.x, TILE.y, false, Image.FORMAT_RGBA8)
			tile.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), (TILE - img.get_size()) / 2)
			if tile.save_png(OUTPUT + item.get("preview", chapter.id + "-" + item.id) + ".png") != OK:
				quit(1)
				return
			canvas.free()
	quit()
