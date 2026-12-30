extends Node3D
## Throws balls at a full rack over a grid of pocket positions and entry angles. Prints carry.
## godot --headless --fixed-fps 144 --path . res://tests/pins.tscn [-- key=value]
func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=")
		PinDeck.tune[kv[0]] = float(kv[1])
	var deck := PinDeck.new()
	add_child(deck)
	deck.build()
	var ball := RigidBody3D.new()
	ball.mass = 6.804
	ball.inertia = Vector3.ONE * 6.804 * 0.00403
	var cs := CollisionShape3D.new()
	var sp := SphereShape3D.new()
	sp.radius = BallMotion.R; cs.shape = sp; ball.add_child(cs)
	ball.continuous_cd = true
	ball.physics_material_override = PhysicsMaterial.new()
	ball.physics_material_override.friction = 0.12
	add_child(ball)
	for i in 60: await get_tree().physics_frame
	print("idle rack still up: ", range(10).filter(deck.is_up).size())
	var leaves := {}
	for ang in [2.0, 4.0, 6.0]:
		var row := "%d deg " % ang
		for b in [14.0, 15.0, 16.0, 16.75, 17.5, 18.25, 19.0, 20.0, 21.0]:
			var x10 := 0
			var sum := 0
			var n := 14
			for k in n:
				deck.full_rack()
				var v := 6.35 + 0.05 * (k % 4)
				var a := deg_to_rad(ang + 0.2 * (k % 3 - 1))
				var vel := Vector3(-sin(a), 0, -cos(a)) * v
				var bd: float = b + (float(k) / n - 0.5) * 0.6
				ball.global_transform = Transform3D(Basis(), Vector3(Lane.board_to_x(bd) + tan(a) * 0.45, BallMotion.R, -(Lane.LENGTH - 0.45)))
				ball.linear_velocity = vel
				ball.angular_velocity = Vector3(vel.z / BallMotion.R, 1, -vel.x / BallMotion.R)
				for i in 144 * 4: await get_tree().physics_frame
				var left := range(10).filter(deck.is_up).map(func(i): return i + 1)
				sum += 10 - left.size()
				if left.is_empty(): x10 += 1
				if b == 17.5 and ang > 3.0: leaves[str(left)] = leaves.get(str(left), 0) + 1
			row += "| %.2f: %d%% %.1f " % [b, 100 * x10 / n, float(sum) / n]
		print(row)
	print(leaves)
	get_tree().quit()
