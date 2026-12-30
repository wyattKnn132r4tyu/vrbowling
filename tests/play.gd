extends Node
## Plays the real game with automatic throws. shots=N plays N balls; pics=1 saves screenshots to /tmp/shot_*.png.
func _ready() -> void:
	var arg := {}
	for a in OS.get_cmdline_user_args(): arg[a.split("=")[0]] = a.split("=")[1]
	seed(int(arg.get("seed", "1")))
	var g: Node = load("res://main.tscn").instantiate()
	add_child(g)
	for i in 20: await get_tree().process_frame
	if arg.has("pics"):
		await snap("start")
		g.origin.position = Vector3(0.35, -0.45, 2.75); g.origin.rotation.y = -0.75
		for i in 3: await get_tree().process_frame
		await snap("rack")
		g.origin.rotation.y = 0; g.origin.position = Vector3(0, -0.7, -14.5)
		for i in 3: await get_tree().process_frame
		await snap("pins")
		g.auto_throw(2)
		for i in 2000:
			await get_tree().physics_frame
			if g.state == 4 and g.clock > 0.12: break
		await snap("hit")
		get_tree().quit(); return
	var n := int(arg.get("shots", "21"))
	for i in n:
		g.auto_throw(i % 3)
		var p: int = await g.shot_done
		print(g.active.spec.name, " | ", p, " | mph %.1f entry %.2f board %.2f" % [g.shot.mph, g.shot.entry, g.shot.board], " | ", g.board.lines[0], " | total ", Score.total(g.rolls))
		await get_tree().process_frame
	get_tree().quit()

func snap(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("/tmp/shot_%s.png" % n)
