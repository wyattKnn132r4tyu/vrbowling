class_name Scoreboard
extends Node3D
## Overhead monitor. Redraws only when the score changes.
var view := SubViewport.new()
var canvas := Control.new()
var rolls: Array = []
var title := "Practice"
var lines: Array = ["Grab a ball and throw it."]

func _ready() -> void:
	view.size = Vector2i(1240, 700)
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	canvas.size = Vector2(1240, 700)
	view.add_child(canvas)
	add_child(view)
	canvas.draw.connect(_draw_board)
	var m := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.2, 0.677)
	m.mesh = q
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_texture = view.get_texture()
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.material_override = mat
	add_child(m)

func show_score(r: Array, t: String, l: Array) -> void:
	rolls = r; title = t; lines = l
	canvas.queue_redraw()
	view.render_target_update_mode = SubViewport.UPDATE_ONCE

func _draw_board() -> void:
	var f := ThemeDB.fallback_font
	canvas.draw_rect(Rect2(0, 0, 1240, 700), Color("10182b"))
	canvas.draw_rect(Rect2(0, 0, 1240, 92), Color("b3272d"))
	canvas.draw_string(f, Vector2(32, 64), title, HORIZONTAL_ALIGNMENT_LEFT, 900, 50)
	canvas.draw_string(f, Vector2(960, 68), str(Score.total(rolls)), HORIZONTAL_ALIGNMENT_RIGHT, 248, 62)
	var fs := Score.frames(rolls)
	for i in 10:
		var w := 112.0 if i < 9 else 160.0
		var x := 32.0 + i * 113.0
		canvas.draw_rect(Rect2(x, 130, w, 190), Color("1d2a49"))
		canvas.draw_string(f, Vector2(x, 164), str(i + 1), HORIZONTAL_ALIGNMENT_CENTER, w, 26, Color("8fa3d1"))
		var mk := Score.marks(fs[i], i == 9)
		var cw := w / (2.0 if i < 9 else 3.0)
		for k in mk.size(): canvas.draw_string(f, Vector2(x + k * cw, 220), mk[k], HORIZONTAL_ALIGNMENT_CENTER, cw, 46)
		if fs[i].total != null: canvas.draw_string(f, Vector2(x, 298), str(fs[i].total), HORIZONTAL_ALIGNMENT_CENTER, w, 46, Color("ffd45c"))
	for i in lines.size(): canvas.draw_string(f, Vector2(32, 400 + i * 66), lines[i], HORIZONTAL_ALIGNMENT_LEFT, 1180, 44, Color.WHITE if i == 0 else Color("b9c7ea"))
