class_name BallMotion
extends RefCounted
## Rolls a ball down an oiled lane. x right, y up, -z toward the pins.
## RG sets the moment of inertia. Cover, surface and differential set friction. Skid, hook and roll come out of that.
const G := 9.81
const R := 4.25 * 0.0254
const COVER := { # dry friction, oil it can cut through, feet before friction catches up
	"polyester": [0.105, 1.6, 1.5], "urethane": [0.178, 4.6, 3.4], "pearl": [0.200, 2.5, 1.6],
	"hybrid": [0.195, 3.1, 2.2], "solid": [0.190, 3.7, 2.8],
}
var mass: float
var k2: float
var dry: float
var wet: float
var cut: float
var lag: float
var pos := Vector3.ZERO
var vel := Vector3.ZERO
var spin := Vector3.ZERO
var gutter := 0
var grip := 0.02
var rolled_at := -1.0

func _init(ball: Dictionary) -> void:
	var c: Array = COVER.get(ball.cover, COVER.solid)
	var fin := str(ball.get("finish", "")).to_lower()
	var re := RegEx.create_from_string("\\d{3,5}")
	var nums := re.search_all(fin)
	var polished := fin.contains("polish") or fin.contains("compound") or fin.contains("gloss")
	var grit := float(nums[-1].get_string()) if nums else (4000.0 if polished else 3000.0)
	var surf := clampf(pow(3000.0 / grit, 0.22), 0.85, 1.5) * (0.85 if polished else 1.0)
	var idiff := float(ball.idiff) if ball.get("idiff") != null else 0.0
	var flare := 0.76 + 0.24 * clampf(float(ball.diff) / 0.045, 0.0, 1.35)
	mass = 15.0 * 0.45359237
	k2 = pow(float(ball.rg) * 0.0254, 2)
	dry = c[0] * (0.86 + 0.14 * flare) * (0.94 + 0.06 * surf)
	wet = 0.018 + 0.012 * (surf - 0.85)
	cut = c[1] * surf * flare
	lag = c[2] * 0.3048 * (1.0 - clampf(idiff / 0.02, 0.0, 1.0) * 0.35)

## speed m/s, angle deg (+ right), rot = axis rotation deg, hand 1 right / -1 left
func release(x: float, speed: float, angle: float, rpm: float, rot: float, tilt := 12.0, hand := 1) -> void:
	var a := deg_to_rad(angle)
	var w := rpm * PI / 30.0
	var c := cos(deg_to_rad(tilt))
	pos = Vector3(x, R, -0.25)
	vel = Vector3(sin(a), 0, -cos(a)) * speed
	spin = Vector3(-w * cos(deg_to_rad(rot)) * c, hand * w * sin(deg_to_rad(tilt)), hand * w * sin(deg_to_rad(rot)) * c)
	reset()

func reset() -> void:
	gutter = 0
	grip = wet
	rolled_at = -1.0

func step(dt: float, lane: Lane) -> void:
	var d := -pos.z
	if gutter == 0:
		var ux := vel.x + R * spin.z
		var uz := vel.z - R * spin.x
		var u := sqrt(ux * ux + uz * uz)
		var target := 0.08 if d < 0.0 else wet + (dry - wet) / (1.0 + pow(lane.at(pos.x, d) / cut, 1.4))
		grip += (target - grip) * minf(1.0, absf(vel.z) * dt / lag)
		if u > grip * G * dt * (1.0 + R * R / k2):
			var ax := -grip * G * ux / u
			var az := -grip * G * uz / u
			vel.x += ax * dt; vel.z += az * dt
			spin.z += R * ax * dt / k2; spin.x -= R * az * dt / k2
		else:
			var q := 1.0 / (1.0 + R * R / k2)
			vel.x -= ux * q; vel.z -= uz * q
			spin.z -= R * ux * q / k2; spin.x += R * uz * q / k2
			if rolled_at < 0.0: rolled_at = d
			var f := 1.0 - 0.01 * G * dt / maxf(1.0, vel.length())
			vel.x *= f; vel.z *= f; spin.x *= f; spin.z *= f
		spin.y *= 1.0 - 0.12 * dt
		if d > 0.0 and absf(pos.x) > Lane.WIDTH / 2.0: gutter = int(signf(pos.x))
	else:
		var c := gutter * (Lane.WIDTH / 2.0 + 4.6 * 0.0254)
		pos.x += (c - pos.x) * minf(1.0, 10.0 * dt)
		pos.y += (R - 0.075 - pos.y) * minf(1.0, 14.0 * dt)
		vel.x *= 1.0 - 6.0 * dt
		spin.x = vel.z / R; spin.z *= 1.0 - 5.0 * dt
	pos.x += vel.x * dt
	pos.z += vel.z * dt
	if gutter != 0 and vel.z > -1.5: vel.z = -1.5

## Fast run used by bots and the aim helper. Returns what the ball does at the pins.
func roll(lane: Lane, dt := 1.0 / 120.0) -> Dictionary:
	var out := -99.0
	var out_d := 0.0
	var side := signf(spin.z) if spin.z != 0.0 else 1.0
	var t := 0.0
	while pos.z > -(Lane.LENGTH - 0.4) and t < 9.0:
		step(dt, lane)
		t += dt
		if side * pos.x > out: out = side * pos.x; out_d = -pos.z
	var x := pos.x + vel.x / -vel.z * (Lane.LENGTH + pos.z)
	return {"board": Lane.x_to_board(x), "angle": rad_to_deg(atan2(-side * vel.x, -vel.z)), "speed": vel.length() / 0.44704,
		"gutter": gutter != 0, "break_board": Lane.x_to_board(side * out), "break_ft": out_d / 0.3048, "roll_ft": rolled_at / 0.3048}
