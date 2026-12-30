extends Node3D
## One lane, three balls, full ten-frame game. VR when a headset is there; otherwise a flat view (Space throws, 1-3 picks a ball).
enum S { RACK, HELD, AIR, LANE, DECK, WAIT }
const BALL_FILES := {"house-15": "house-ball", "hammer-purple-pearl-urethane-78d": "hammer-purple-78d", "radical-no-doubt": "radical-no-doubt"}
const RACK_X := 0.892
var lane := Lane.new("house")
var deck := PinDeck.new()
var board := Scoreboard.new()
var origin := XROrigin3D.new()
var hands: Array[Hand] = []
var balls: Array = [] # {spec, body, motion, slot}
var active: Dictionary = {}
var holder: Hand
var state := S.RACK
var clock := 0.0
var last_foot := -1
var rolls: Array = []
var shot := {}
var sweep := MeshInstance3D.new()
var snd := {}
var last_hit := 0.0
var in_vr := false
signal shot_done(pins: int)

func _ready() -> void:
	add_child(Alley.new())
	_setup_view()
	add_child(deck)
	var pin_mesh := make_pin()
	deck.build(pin_mesh)
	for p in deck.pins:
		var twin := MeshInstance3D.new()
		twin.mesh = pin_mesh
		Reflected.attach(self, p.get_node("Mesh"), twin, 0.055)
	deck.pin_hit.connect(_on_pin_hit)
	_load_balls()
	board.position = Vector3(0, 2.73, -0.545)
	add_child(board)
	for i in [-2, -1, 1, 2]: # neighbours' monitors
		var idle := Scoreboard.new()
		idle.position = Vector3(i * 1.784, 2.73, -0.545)
		add_child(idle)
		idle.show_score([], "Lane %d" % (i + 3), ["Open lane"])
	var bar := BoxMesh.new()
	bar.size = Vector3(1.45, 0.16, 0.05)
	var bm := StandardMaterial3D.new()
	bm.albedo_color = Color(0.12, 0.12, 0.14); bm.roughness = 0.5
	sweep.mesh = bar; sweep.material_override = bm; sweep.visible = false
	add_child(sweep)
	for n in ["roll", "drop", "machine", "room", "pin0", "pin1", "pin2", "pin3", "pin4"]:
		var s: AudioStreamWAV = load("res://assets/audio/%s.wav" % n)
		if n in ["roll", "room"]:
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_end = int(s.get_length() * s.mix_rate)
		var a := AudioStreamPlayer3D.new()
		a.stream = s; a.unit_size = 7.0; a.max_polyphony = 6; a.max_db = 3
		add_child(a); snd[n] = a
	snd.room.volume_db = -20; snd.room.position = Vector3(0, 2.5, -6); snd.room.unit_size = 30; snd.room.play()
	_show()

func _setup_view() -> void:
	origin.position = Vector3(0, 0, 3.4)
	add_child(origin)
	var cam := XRCamera3D.new()
	cam.position.y = 1.62; cam.near = 0.05; cam.far = 60
	origin.add_child(cam)
	var xr := XRServer.find_interface("OpenXR")
	if xr and (xr.is_initialized() or xr.initialize()):
		in_vr = true
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		get_viewport().use_xr = true
		for t in ["left_hand", "right_hand"]:
			var h := Hand.new()
			h.tracker = t; h.pose = "grip"
			origin.add_child(h); hands.append(h)
	else:
		cam.fov = 62; cam.rotation.x = -0.09

static func make_pin() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var c := Curve2D.new() # smooth profile through the real USBC points
	var P := PinDeck.PROFILE
	for i in P.size():
		var a: Vector2 = Vector2(P[maxi(0, i - 1)][1] / 2.0, P[maxi(0, i - 1)][0])
		var b: Vector2 = Vector2(P[mini(P.size() - 1, i + 1)][1] / 2.0, P[mini(P.size() - 1, i + 1)][0])
		c.add_point(Vector2(P[i][1] / 2.0, P[i][0]), -(b - a) / 6.0, (b - a) / 6.0)
	var pts := c.tessellate_even_length(5, 0.35)
	pts.append(Vector2(0, 15.0))
	var seg := 28
	for j in pts.size():
		var t := (pts[mini(j + 1, pts.size() - 1)] - pts[maxi(j - 1, 0)]).normalized()
		for i in seg + 1:
			var a := i * TAU / seg
			var h := pts[j].y
			var col := Color(0.80, 0.78, 0.72)
			if (h > 9.75 and h < 10.25) or (h > 10.75 and h < 11.25): col = Color(0.62, 0.035, 0.03)
			elif h < 0.6: col = Color(0.42, 0.40, 0.36)
			st.set_color(col)
			st.set_normal(Vector3(cos(a) * t.y, -t.x, sin(a) * t.y).normalized())
			st.add_vertex(Vector3(cos(a) * pts[j].x, h, sin(a) * pts[j].x) * 0.0254)
	for j in pts.size() - 1:
		for i in seg:
			var k := j * (seg + 1) + i
			for q in [k, k + 1, k + seg + 1, k + 1, k + seg + 2, k + seg + 1]: st.add_index(q)
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.28
	st.set_material(m)
	return st.commit()

func _load_balls() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/balls.json"))
	for i in data.starters.size():
		var id: String = data.starters[i]
		var spec: Dictionary = data.balls.filter(func(b): return b.id == id)[0]
		var body := RigidBody3D.new()
		var motion := BallMotion.new(spec)
		body.mass = motion.mass
		body.inertia = Vector3.ONE * motion.mass * motion.k2
		body.continuous_cd = true
		body.physics_material_override = PhysicsMaterial.new()
		body.physics_material_override.friction = 0.12
		var cs := CollisionShape3D.new()
		var sp := SphereShape3D.new()
		sp.radius = BallMotion.R; cs.shape = sp
		body.add_child(cs)
		body.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
		body.freeze = true
		body.collision_layer = 0; body.collision_mask = 0
		add_child(body)
		var scn: Node = load("res://assets/balls/%s.glb" % BALL_FILES[id]).instantiate()
		for c in scn.find_children("*_cutaway*", "", true, false): c.free()
		body.add_child(scn)
		Reflected.attach(self, body, scn.duplicate(), BallMotion.R)
		balls.append({"spec": spec, "body": body, "motion": motion, "slot": Vector3(RACK_X, 0.5 + BallMotion.R, 1.78 + i * 0.29)})
		_to_rack(balls[-1])

func _to_rack(b: Dictionary) -> void:
	b.body.freeze = true
	b.body.collision_layer = 0; b.body.collision_mask = 0
	b.body.global_transform = Transform3D(Basis.from_euler(Vector3(0.5, 0.4, 0)), b.slot)

func _process(dt: float) -> void:
	if not in_vr: return
	var stick := hands[0].get_vector2("primary")
	if stick.length() > 0.2:
		origin.position.x = clampf(origin.position.x + stick.x * dt * 1.2, -1.4, 0.5)
		origin.position.z = clampf(origin.position.z - stick.y * dt * 1.2, 0.8, 4.4)
	for h in hands:
		var grip := maxf(h.get_float("grip"), h.get_float("trigger"))
		if state == S.RACK and grip > 0.6:
			for b in balls:
				if h.ball_point().distance_to(b.body.global_position) < 0.2:
					active = b; holder = h; state = S.HELD
					h.trigger_haptic_pulse("haptic", 0, 0.6, 0.08, 0)
					break
		elif state == S.HELD and h == holder:
			if grip < 0.35: _let_go()
	if state == S.HELD: # a little lag makes the ball feel heavy
		var b: RigidBody3D = active.body
		var want := Transform3D(holder.global_basis.orthonormalized() * Basis.from_euler(Vector3(-0.9, 0, 0)), holder.ball_point())
		b.global_transform = b.global_transform.interpolate_with(want, 1.0 - exp(-dt * 38.0))

func _let_go() -> void:
	var t := holder.throw()
	holder.trigger_haptic_pulse("haptic", 0, 0.3, 0.05, 0)
	if t.vel.z > -1.5: # not a throw, so it goes back on the rack
		_to_rack(active); state = S.RACK; return
	launch(active.body.global_position, t.vel, t.spin)

func launch(from: Vector3, vel: Vector3, spin: Vector3) -> void:
	var m: BallMotion = active.motion
	m.pos = from; m.vel = vel; m.spin = spin
	m.reset()
	state = S.AIR; clock = 0.0; last_foot = -1
	shot = {"mph": Vector2(vel.x, vel.z).length() / 0.44704, "rpm": spin.length() * 30.0 / PI, "out": -9.0, "side": 1.0 if spin.z >= 0 else -1.0}

func _physics_process(dt: float) -> void:
	clock += dt
	match state:
		S.AIR:
			var m: BallMotion = active.motion
			m.vel.y -= 9.81 * dt
			m.pos += m.vel * dt
			if m.pos.y <= BallMotion.R and m.vel.y < 0:
				if m.vel.y < -0.5: _play("drop", m.pos, linear_to_db(clampf(-m.vel.y / 4.0, 0.08, 1.0)))
				m.pos.y = BallMotion.R
				m.vel.y *= -0.16
				if m.vel.y < 0.25:
					m.vel.y = 0; state = S.LANE
					snd.roll.play()
			_pose(m, dt)
		S.LANE:
			var m: BallMotion = active.motion
			for i in 2: m.step(dt / 2, lane)
			_pose(m, dt)
			snd.roll.position = m.pos
			snd.roll.volume_db = linear_to_db(clampf(m.vel.length() / 9.0, 0.05, 1.0))
			snd.roll.pitch_scale = clampf(0.55 + m.vel.length() / 14.0, 0.5, 1.4)
			var foot := int(-m.pos.z / 0.3048)
			if foot != last_foot and m.gutter == 0:
				last_foot = foot
				if m.pos.z < 0: lane.wear(m.pos.x, -m.pos.z)
			if shot.side * m.pos.x > shot.out and m.pos.z < 0:
				shot.out = shot.side * m.pos.x; shot.out_ft = -m.pos.z / 0.3048
			if -m.pos.z > Lane.LENGTH - 0.45:
				shot.gutter = m.gutter != 0
				shot.entry = rad_to_deg(atan2(-shot.side * m.vel.x, -m.vel.z))
				shot.board = Lane.x_to_board(m.pos.x + m.vel.x / -m.vel.z * 0.45)
				if m.gutter == 0:
					var b: RigidBody3D = active.body
					b.collision_layer = 1; b.collision_mask = 1
					b.freeze = false
					b.linear_velocity = m.vel; b.angular_velocity = m.spin
				state = S.DECK; clock = 0.0
			elif clock > 14.0: # stopped on the approach
				_to_rack(active); snd.roll.stop(); state = S.RACK
		S.DECK:
			if active.motion.gutter != 0:
				var m: BallMotion = active.motion
				m.step(dt, lane); _pose(m, dt)
			if clock > 0.25: snd.roll.stop()
			if (clock > 2.4 and deck.settled()) or clock > 6.0: _finish()

func _pose(m: BallMotion, dt: float) -> void:
	var b: RigidBody3D = active.body
	var r := b.global_basis.orthonormalized()
	if m.spin.length() > 0.01: r = Basis(m.spin.normalized(), m.spin.length() * dt) * r
	b.global_transform = Transform3D(r.orthonormalized(), m.pos)

func _finish() -> void:
	state = S.WAIT
	_to_rack(active)
	var before := deck.standing.size()
	_play("machine", Vector3(0, 0.5, -Lane.LENGTH), -4)
	var z := -(Lane.LENGTH - 0.32)
	sweep.visible = true
	sweep.position = Vector3(0, 0.9, z)
	var tw := create_tween()
	tw.tween_property(sweep, "position:y", 0.1, 0.35)
	await tw.finished
	var n := deck.count_and_clear()
	rolls.append(n)
	tw = create_tween()
	tw.tween_property(sweep, "position:z", z - 1.1, 0.5)
	tw.tween_property(sweep, "position:z", z, 0.4)
	await tw.finished
	if Score.over(rolls):
		_show(n, before)
		await get_tree().create_timer(6.0).timeout
		rolls = []; lane = Lane.new(lane.key)
	if Score.fresh_rack(rolls): deck.full_rack()
	tw = create_tween()
	tw.tween_property(sweep, "position:y", 0.9, 0.3)
	await tw.finished
	sweep.visible = false
	_show(n, before)
	state = S.RACK
	shot_done.emit(n)

func _show(n := -1, before := 10) -> void:
	var l: Array = ["Grab a ball from the rack and throw it."] if n < 0 else [_verdict(n, before), "%.1f mph   %d rpm   entry %.1f°" % [shot.mph, shot.rpm, shot.entry]]
	if n >= 0 and not shot.gutter: l.append("Widest at board %d (%d ft). Hit board %.1f, the pocket is 17.5." % [roundi(Lane.x_to_board(shot.side * shot.out)), roundi(shot.get("out_ft", 0.0)), shot.board])
	board.show_score(rolls, str(active.spec.name) if active else "Lane 3", l)

func _verdict(n: int, before: int) -> String:
	if shot.gutter: return "Gutter ball."
	if n == before: return "Strike!" if before == 10 else "Spare!"
	if before < 10: return "%d down, %d still standing." % [n, before - n]
	var b: float = shot.board if shot.side > 0 else 40.0 - shot.board
	if b > 19.0: return "%d. High on the head pin. Move %s a bit." % [n, "left" if shot.side > 0 else "right"]
	if b < 16.0: return "%d. Light. Move %s a bit." % [n, "right" if shot.side > 0 else "left"]
	if shot.entry < 3.0: return "%d. In the pocket, but too flat to carry." % n
	return "%d. Good ball, bad break." % n

func _play(n: String, at: Vector3, db := 0.0) -> void:
	var a: AudioStreamPlayer3D = snd[n]
	a.position = at; a.volume_db = db
	a.pitch_scale = randf_range(0.93, 1.07)
	a.play()

func _on_pin_hit(speed: float, at: Vector3) -> void:
	if speed < 0.5 or clock - last_hit < 0.012 and clock > last_hit: return
	last_hit = clock
	_play("pin%d" % (randi() % 5), at, linear_to_db(clampf(speed / 7.0, 0.05, 1.0)))

## Flat-screen test throw: solves the angle that finds the pocket, then adds a small human error.
func auto_throw(i := 2, speed_mph := 17.0, rpm := 350.0, rot := 50.0, stand := 24.0, error := 0.3) -> void:
	if state != S.RACK: return
	active = balls[i]
	var best := 0.0
	var best_e := 99.0
	for pass_i in 2:
		var c := best
		var w := 6.0 if pass_i == 0 else 0.5
		for k in 25:
			var a := c - w + 2.0 * w * k / 24.0
			var m := BallMotion.new(active.spec)
			m.release(Lane.board_to_x(stand), speed_mph * 0.44704, a, rpm, rot)
			var r := m.roll(lane)
			if not r.gutter and absf(r.board - 17.5) < best_e: best_e = absf(r.board - 17.5); best = a
	var m2: BallMotion = active.motion
	m2.release(Lane.board_to_x(stand), speed_mph * 0.44704, best + randf_range(-error, error), rpm, rot)
	launch(Vector3(m2.pos.x, 0.2, -0.05), m2.vel, m2.spin)

func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_pressed() and not in_vr:
		match e.keycode:
			KEY_SPACE: auto_throw()
			KEY_1: auto_throw(0)
			KEY_2: auto_throw(1)
			KEY_3: auto_throw(2)
