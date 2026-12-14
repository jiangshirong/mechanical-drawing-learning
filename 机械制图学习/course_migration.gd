extends RefCounted

# Old saves keep one cursor per source chapter. A moved lesson keeps its beat ID.
# Read every source from the same snapshot, even when an old ID is reused.
static func migrate(states: Dictionary, registry: Dictionary) -> void:
	if states.has("navigation_v2"): return
	var old := states.duplicate()
	for id in registry.reorganized:
		var keys: Array = [id]
		for alias in registry.aliases:
			if registry.aliases[alias].chapter == id and old.has("course:"+alias):
				keys.append(alias)
		for source in registry.task_redirects:
			if id in registry.task_redirects[source].values() and source not in keys:
				keys.append(source)
		if not keys.any(func(k): return old.has("course:"+k)): continue
		var course: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://"+registry.chapters[id].course))
		var result := {"observations":{}, "topic_steps":{}}
		for source in keys:
			var saved: Dictionary = old.get("course:"+source,{})
			if saved.is_empty(): continue
			for item in course.observations:
				if item.preview != source+"-"+item.id: continue
				if item.id == saved.get("observation_id",""):
					if not result.has("observation_id"):
						result.observation_id = item.id
						result.observation = saved.get("observation",{})
					result.observations[item.id] = saved.get("observation",{})
				if saved.get("observations",{}).has(item.id):
					result.observations[item.id] = saved.observations[item.id]
			var task_id: String = saved.get("question_task_id","")
			var step: String = saved.get("concept_step_id","")
			step = course.concept.resume_aliases.get(step,step)
			for topic in course.topics:
				if task_id in topic.tasks and not result.has("question_task_id"):
					result.question_task_id = task_id
				for i in range(topic.first,topic.first+topic.count):
					if course.concept.groups[i].beats.any(func(b): return b.id == step):
						if not result.has("concept_step_id"): result.concept_step_id = step
						result.topic_steps[course.concept.groups[topic.first].id] = step
		states["course:"+id] = result
	states["navigation_v2"] = {}
