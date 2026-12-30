class_name Hand
extends XRController3D
## Tracks the hand's recent motion and works out how a released ball should fly.
const WINDOW := 0.09
const SPEED_GAIN := 1.25 # a controller is far lighter than 15 lb, but nobody swings it full speed in a living room
const REV_GAIN := 2.0
var log: Array = [] # [time, ball centre, rotation]

func _ready() -> void:
	var m := MeshInstance3D.new()
	var c := CapsuleMesh.new()
	c.radius = 0.034; c.height = 0.13
	m.mesh = c
	m.rotation.x = PI / 2; m.scale = Vector3(1.15, 1, 0.7)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.09, 0.09, 0.10); mat.roughness = 0.75
	m.material_override = mat; m.name = "Glove"
	add_child(m)

func ball_point() -> Vector3: # the ball sits in the palm, below and ahead of the grip
	return global_transform * Vector3(0, -0.07, -0.07)

func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec() / 1e6
	log.append([now, ball_point(), global_basis.get_rotation_quaternion()])
	while log.size() > 2 and now - log[0][0] > WINDOW: log.pop_front()

## Straight-line fit over the last 90 ms, which ignores tracking jitter that a single frame would pick up.
func throw() -> Dictionary:
	var n := log.size()
	if n < 3: return {"vel": Vector3.ZERO, "spin": Vector3.ZERO}
	var tm := 0.0
	var pm := Vector3.ZERO
	for e in log: tm += e[0] / n; pm += e[1] / n
	var num := Vector3.ZERO
	var den := 1e-9
	for e in log: num += (e[1] - pm) * (e[0] - tm); den += (e[0] - tm) * (e[0] - tm)
	var v := num / den * SPEED_GAIN
	var q: Quaternion = log[-1][2] * log[0][2].inverse()
	if q.w < 0: q = -q
	var w := q.get_axis() * q.get_angle() / maxf(0.02, log[-1][0] - log[0][0]) if q.get_angle() > 0.001 else Vector3.ZERO
	# Backspin from the arm swing is not real ball spin, so only forward roll and side turn count.
	var roll := maxf(absf(w.x), 4.0)
	return {"vel": v.limit_length(11.5), "spin": (Vector3(-roll, w.y * 0.5, w.z) * REV_GAIN).limit_length(58.0)}
