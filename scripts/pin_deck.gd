class_name PinDeck
extends Node3D
## Ten Jolt rigid bodies with real pin mass, balance point and profile, plus the deck, kickbacks and pit.
const IN := 0.0254
const COM := 5.8 * IN
const PROFILE := [[0.0, 2.03], [0.75, 2.828], [2.25, 3.906], [3.375, 4.51], [4.5, 4.766], [5.875, 4.563], [7.25, 3.703], [8.625, 2.472], [9.375, 1.965], [10.0, 1.797], [10.875, 1.87], [11.75, 2.094], [12.625, 2.406], [13.5, 2.547], [14.4, 2.1], [15.0, 0.6]]
const SPOTS := [[0, 0], [-6, 1], [6, 1], [-12, 2], [0, 2], [12, 2], [-18, 3], [-6, 3], [6, 3], [18, 3]]
const DECK_END := Lane.LENGTH + 34.19 * IN
static var tune := {"pin_bounce": 0.2, "pin_fric": 0.45, "deck_fric": 0.45, "wall_bounce": 0.35, "spot_error": 0.004}
signal pin_hit(speed: float, where: Vector3)
var pins: Array[RigidBody3D] = []
var standing: Array[int] = []

static func spot(i: int) -> Vector3:
	return Vector3(SPOTS[i][0] * IN, COM, -(Lane.LENGTH + SPOTS[i][1] * 12.0 * IN * sqrt(3.0) / 2.0))

func _mat(bounce: float, fric: float) -> PhysicsMaterial:
	var m := PhysicsMaterial.new()
	m.bounce = bounce; m.friction = fric
	return m

func _box(size: Vector3, at: Vector3, bounce: float, fric: float) -> void:
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = size; s.margin = 0.001; c.shape = s
	b.add_child(c); b.position = at; b.physics_material_override = _mat(bounce, fric)
	add_child(b)

func _hull(lo: float, hi: float) -> CollisionShape3D:
	var pts := PackedVector3Array()
	for p in PROFILE:
		if p[0] < lo or p[0] > hi: continue
		for a in 14:
			var t := a * TAU / 14.0
			pts.append(Vector3(cos(t) * p[1] / 2.0 * IN, p[0] * IN - COM, sin(t) * p[1] / 2.0 * IN))
	var s := ConvexPolygonShape3D.new()
	s.points = pts; s.margin = 0.001
	var c := CollisionShape3D.new()
	c.shape = s
	return c

func build(mesh: Mesh = null) -> void:
	var front := Lane.LENGTH - 1.5
	var mid := -(front + DECK_END) / 2.0
	var ln := DECK_END - front
	_box(Vector3(Lane.WIDTH, 0.2, ln), Vector3(0, -0.1, mid), 0.1, tune.deck_fric)
	for s in [-1, 1]:
		_box(Vector3(9.25 * IN, 0.1, ln), Vector3(s * (Lane.WIDTH / 2 + 4.625 * IN), -0.14, mid), 0.1, 0.35)
		_box(Vector3(0.1, 1.2, 2.2), Vector3(s * (Lane.WIDTH / 2 + 9.25 * IN + 0.05), 0.35, -(Lane.LENGTH + 0.75)), tune.wall_bounce, 0.4)
	_box(Vector3(2, 0.1, 1.4), Vector3(0, -0.27, -(DECK_END + 0.7)), 0.0, 0.9)
	_box(Vector3(2, 1.8, 0.1), Vector3(0, 0.5, -(DECK_END + 0.95)), 0.0, 0.8)
	for i in 10:
		var b := RigidBody3D.new()
		b.mass = 1.6
		b.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
		b.center_of_mass = Vector3.ZERO
		b.inertia = Vector3(0.0152, 0.0021, 0.0152)
		b.continuous_cd = true
		b.physics_material_override = _mat(tune.pin_bounce, tune.pin_fric)
		b.add_child(_hull(0, 10)); b.add_child(_hull(10, 15))
		b.contact_monitor = true; b.max_contacts_reported = 3
		b.body_entered.connect(func(o): if o is RigidBody3D: pin_hit.emit((b.linear_velocity - o.linear_velocity).length(), b.global_position))
		if mesh:
			var m := MeshInstance3D.new()
			m.mesh = mesh; m.position.y = -COM; m.name = "Mesh"
			b.add_child(m)
		add_child(b)
		pins.append(b)
	full_rack()

func place(i: int, at: Vector3) -> void:
	var b := pins[i]
	b.freeze = false
	b.linear_velocity = Vector3.ZERO; b.angular_velocity = Vector3.ZERO
	b.global_transform = Transform3D(Basis(), at)
	b.visible = true
	b.process_mode = Node.PROCESS_MODE_INHERIT

func remove(i: int) -> void:
	pins[i].visible = false
	pins[i].global_position = Vector3(0, -50 - i, 0)
	pins[i].freeze = true

func full_rack() -> void:
	standing.assign(range(10))
	var e: float = tune.spot_error # real pinsetters are a few mm off
	for i in 10: place(i, spot(i) + Vector3(randf_range(-e, e), 0, randf_range(-e, e)))

func is_up(i: int) -> bool:
	var p := pins[i].global_position
	return pins[i].global_basis.y.y > 0.9 and p.y > COM - 0.03 and absf(p.x) < Lane.WIDTH / 2 and -p.z < DECK_END

func settled() -> bool:
	for i in standing:
		var p := pins[i].global_position
		if p.y < -0.02 or -p.z > DECK_END: continue
		if pins[i].linear_velocity.length() > 0.05 or pins[i].angular_velocity.length() > 0.2: return false
	return true

## Counts the pins knocked down and clears them. Pins that slid but stayed up keep their new spot, as in real bowling.
func count_and_clear() -> int:
	var up: Array[int] = []
	for i in standing:
		if is_up(i): up.append(i)
	var n := standing.size() - up.size()
	for i in standing:
		if i in up: place(i, Vector3(pins[i].global_position.x, COM, pins[i].global_position.z))
		else: remove(i)
	standing = up
	return n
