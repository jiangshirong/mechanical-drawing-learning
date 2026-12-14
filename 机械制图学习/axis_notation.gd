extends RefCounted
# Native typesetting for the two unfolded Y axes. Source notation stays Y_H/Y_W.
const SUB_SCALE := .7
const SUB_DROP := .22
static var tokens := RegEx.create_from_string("Y_([HW])")

static func size(font:Font,text:String,font_size:int)->Vector2:
	if text!="Y_H" and text!="Y_W":
		return font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size)
	var base:=font.get_string_size("Y",HORIZONTAL_ALIGNMENT_LEFT,-1,font_size)
	var sub:=font.get_string_size(text.right(1),HORIZONTAL_ALIGNMENT_LEFT,-1,roundi(font_size*SUB_SCALE))
	return Vector2(base.x+sub.x,base.y)

static func draw(canvas:CanvasItem,font:Font,at:Vector2,text:String,font_size:int,color:Color)->void:
	if text!="Y_H" and text!="Y_W":
		canvas.draw_string(font,at,text,HORIZONTAL_ALIGNMENT_LEFT,-1,font_size,color)
		return
	canvas.draw_string(font,at,"Y",HORIZONTAL_ALIGNMENT_LEFT,-1,font_size,color)
	var offset:=Vector2(font.get_string_size("Y",HORIZONTAL_ALIGNMENT_LEFT,-1,font_size).x,font_size*SUB_DROP)
	canvas.draw_string(font,at+offset,text.right(1),HORIZONTAL_ALIGNMENT_LEFT,-1,roundi(font_size*SUB_SCALE),color)

static func set_copy(label:RichTextLabel,text:String)->void:
	var matches:=tokens.search_all(text)
	if matches.is_empty():
		label.text=text
		return
	label.clear()
	var font:=FontVariation.new()
	font.base_font=label.get_theme_font("normal_font")
	font.baseline_offset=SUB_DROP/SUB_SCALE
	var font_size:=roundi(label.get_theme_font_size("normal_font_size")*SUB_SCALE)
	var cursor:=0
	for token in matches:
		label.add_text(text.substr(cursor,token.get_start()-cursor)+"Y")
		label.push_font(font,font_size)
		label.add_text(token.get_string(1))
		label.pop()
		cursor=token.get_end()
	label.add_text(text.substr(cursor))

static func visible_count(text:String,count:int)->int:
	if count<0:return count
	var result:=count
	for token in tokens.search_all(text):
		if token.get_start()+1<count:result-=1
	return result
