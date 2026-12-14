extends RefCounted

const READABLE_WIDTH := 280.0

# Position the caption once per beat against both its initial and final
# evidence. The card lives above the stage and never participates in its layout.
static func place(workspace) -> void:
	var stage_bounds: Rect2 = workspace.stage.get_global_rect().grow(-10)
	if stage_bounds.size.x < 220 or stage_bounds.size.y < 100:
		return
	var player = workspace.player
	var states: Array = [player.before[player.current], player.after[player.current]]
	for frame in player.routes[player.current]:
		states.append(frame.state)
	var anchors: Array = workspace.current_beat.get("anchor", [])
	var changing := anchors.filter(func(id): return states[0].parts.get(id,{}) != states[1].parts.get(id,{}))
	if not changing.is_empty():
		anchors = changing
	var occupied: Array[Rect2] = []
	var targets: Array[Rect2] = []
	var controls := Rect2()
	if workspace.paper.is_visible_in_tree():
		collect_paper(workspace.paper, states, anchors, occupied, targets)
	if workspace.space.visible:
		collect_space(workspace.space, states, anchors, occupied, targets)
		controls = workspace.space.view_controls.get_global_rect().grow(6)
	if targets.is_empty():
		var subject: Control = workspace.space if workspace.space.visible else workspace.paper
		targets.append(Rect2(subject.get_global_rect().get_center(),Vector2.ZERO))
	var font: Font = workspace.copy.get_theme_font("normal_font")
	var font_size: int = workspace.copy.get_theme_font_size("normal_font_size")
	var best_tier := 3
	var best_score := INF
	var best := Rect2(stage_bounds.position, Vector2(300, 100))
	# A clear readable-width card wins over any narrow card. Search those widths first.
	for width: float in [280.0, 320.0, 340.0, 410.0, 490.0, 150.0, 164.0, 196.0, 230.0, 250.0]:
		if width < READABLE_WIDTH and best_tier == 0:
			break
		if width > stage_bounds.size.x:
			continue
		var text_size := font.get_multiline_string_size(workspace.copy.get_parsed_text(), HORIZONTAL_ALIGNMENT_LEFT, width - 34, font_size)
		var height := ceilf(text_size.y) + 25.0 + (28.0 if workspace.problem_title.visible else 0.0)
		var extent := Vector2(width, height)
		var base_score := height * .22 + width * .03 + maxf(0.0,READABLE_WIDTH-width)*.55
		var last := stage_bounds.end - extent
		var candidates: Array[Vector2] = []
		for target in targets:
			var centre := target.get_center()
			candidates.append_array([
				Vector2(target.position.x - width - 14, centre.y - height / 2),
				Vector2(target.end.x + 14, centre.y - height / 2),
			])
			for offset: float in [-48.0,-24.0,0.0,24.0,48.0]:
				var x := centre.x - width / 2 + offset
				candidates.append(Vector2(x, target.position.y - height - 20))
				candidates.append(Vector2(x, target.end.y + 20))
		for row in range(6):
			for col in range(7):
				candidates.append(Vector2(lerpf(stage_bounds.position.x,last.x,col/6.0), lerpf(stage_bounds.position.y,last.y,row/5.0)))
		for origin in candidates:
			var rect := Rect2(origin.clamp(stage_bounds.position,last.max(stage_bounds.position)),extent)
			if rect.intersects(controls):
				continue
			var distance := INF
			var penalty := 0.0
			for target in targets:
				var gap := (target.position - rect.end).max(rect.position - target.end).max(Vector2.ZERO)
				distance = minf(distance,gap.length())
				if rect.intersects(target):
					penalty += 900.0 + rect.intersection(target).get_area() * .14
					if best_tier == 0:
						break
			if best_tier == 0 and (penalty > 0.0 or distance + base_score >= best_score):
				continue
			for obstruction in occupied:
				if rect.intersects(obstruction):
					penalty += 450.0 + rect.intersection(obstruction).get_area() * .06
					if best_tier == 0:
						break
			# Keep a readable line length whenever an unobstructed normal card fits.
			# Narrow cards are for tight gaps, such as the margin of a full drawing.
			var tier := 2 if penalty > 0.0 else int(width < READABLE_WIDTH)
			var score := distance + penalty + base_score
			if tier < best_tier or (tier == best_tier and (score < best_score or (score == best_score and width < best.size.x))):
				best_tier = tier
				best_score = score
				best = rect
	workspace.copy.custom_minimum_size.x = best.size.x - 34
	workspace.copy.size.x = best.size.x - 34
	workspace.copy.update_minimum_size()
	workspace.caption.size = best.size
	workspace.caption.global_position = best.position


static func collect_paper(paper, states: Array, anchors: Array, occupied: Array[Rect2], targets: Array[Rect2]) -> void:
	var saved: Dictionary = paper.state
	for state in states:
		if state.scene != paper.scene.id:
			continue
		paper.state = state
		paper.layout_views()
		for id in paper.scene.entities:
			var entity: Dictionary = paper.scene.entities[id]
			if state.parts.get(id,{}).get("visibility",entity.get("initial",1)) <= .01:
				continue
			if entity.has("sheet_mark"):
				var mark:Vector2=paper.sheet_point(entity.sheet_mark.at)
				add_bounds(PackedVector2Array([mark-Vector2(19,25),mark+Vector2(6,6)]),paper.global_position,id in anchors,occupied,targets)
			for view in paper.transforms:
				var points := PackedVector2Array()
				if view=="front" and entity.has("paper_tool"):
					var transform:Transform2D=paper.tool_transform(entity.paper_tool,state.parts[id])
					for corner in entity.paper_tool.outline:
						points.append(transform*Vector2(corner[0],corner[1]))
				if view=="front" and entity.has("tool_edge"):
					points=paper.tool_edge_points(entity.tool_edge,state)
				for line in entity.get("paths",{}).get(view,[]):
					for point in line.points:
						points.append(paper.at(point,view))
				for point in entity.get("dots",{}).get(view,[]):
					points.append(paper.at(point,view))
				for label in entity.get("labels",[]):
					if label.view == view:
						var pos: Vector2 = paper.at(label.at,view)
						var extent: Vector2 = preload("res://axis_notation.gd").size(paper.get_theme_default_font(),label.text,int(label.get("size",20)))
						points.append(pos - Vector2(6,extent.y + 8))
						points.append(pos + Vector2(extent.x + 14,8))
						# Keep a full text line clear around axis names, including subscripts.
						if label.text in ["Y_H","Y_W"]:
							var axis_box:=Rect2(paper.global_position+pos-Vector2(8,extent.y+12),extent+Vector2(28,40))
							if not occupied.has(axis_box):occupied.append(axis_box)
				if entity.get("view","front") == view and entity.has("rect"):
					var box: Array = entity.rect
					points.append(paper.at([box[0],box[1]],view))
					points.append(paper.at([box[0]+box[2],box[1]+box[3]],view))
				if entity.has("brace") and entity.brace.view == view:
					points.append(paper.at(entity.brace.a,view) - Vector2(25,25))
					points.append(paper.at(entity.brace.b,view) + Vector2(25,25))
				add_bounds(points,paper.global_position,id in anchors,occupied,targets)
			for line in entity.get("sheet_paths",[]):
				var points := PackedVector2Array()
				for anchor in line.points:
					points.append(paper.sheet_point(anchor))
				for i in range(points.size()-1):
					var a := points[i]
					var b := points[i+1]
					# Leave the blank triangles on either side of a diagonal available.
					var pieces := 6 if absf(a.x-b.x)>8 and absf(a.y-b.y)>8 else 1
					for piece in range(pieces):
						var ends := PackedVector2Array([a.lerp(b,float(piece)/pieces),a.lerp(b,float(piece+1)/pieces)])
						add_bounds(ends,paper.global_position,id in anchors,occupied,targets)
		for view in paper.view_rects:
			if paper.view_rects.size() > 1:
				var title := Rect2(paper.global_position + paper.view_rects[view].position,Vector2(100,22))
				if not occupied.has(title):
					occupied.append(title)
	paper.state = saved
	paper.layout_views()


static func collect_space(space, states: Array, anchors: Array, occupied: Array[Rect2], targets: Array[Rect2]) -> void:
	for state in states:
		if state.scene != space.active_scene:
			continue
		for id in space.scene.entities:
			var entity: Dictionary = space.scene.entities[id]
			var pose: Dictionary = state.parts.get(id,{})
			if pose.get("visibility",entity.get("initial",1)) <= .01:
				continue
			var node: Dictionary = space.pools[space.active_scene].nodes[id]
			var corners: Array[Vector3] = []
			if not node.faces.is_empty():
				for i in range(8):
					corners.append(node.bounds.get_endpoint(i))
			else:
				for line in node.draws:
					for vertex in line.vertices:
						corners.append(vertex)
			var points := PackedVector2Array()
			var shift: Vector3 = space.xyz(pose.get("move",[0,0,0]))
			var angle := deg_to_rad(float(pose.get("angle",0)))
			for vertex in corners:
				points.append(space.camera.unproject_position(vertex.rotated(Vector3.UP,angle) + shift))
			add_bounds(points,space.global_position,id in anchors or (anchors.is_empty() and not node.faces.is_empty()),occupied,targets)
			for label in entity.get("world_labels",[]):
				var position:Vector2=space.camera.unproject_position(space.xyz(label.at).rotated(Vector3.UP,angle)+shift)
				var extent:=Vector2(str(label.text).length()*8+6,20)
				add_bounds(PackedVector2Array([position-extent,position+extent]),space.global_position,id in anchors,occupied,targets)


static func add_bounds(points: PackedVector2Array, offset: Vector2, focus: bool, occupied: Array[Rect2], targets: Array[Rect2]) -> void:
	if points.is_empty():
		return
	var box := Rect2(points[0] + offset,Vector2.ZERO)
	for point in points:
		box = box.expand(point + offset)
	box = box.grow(8)
	if not occupied.has(box):
		occupied.append(box)
	if focus and not targets.has(box):
		targets.append(box)
