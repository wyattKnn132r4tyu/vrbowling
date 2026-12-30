class_name Reflected
extends Node3D
## Gives a moving mesh a mirrored twin under the lane and a soft contact shadow.
var target: Node3D
var twin: Node3D
var blob: MeshInstance3D
var radius := 0.1
static var blob_mat: StandardMaterial3D

static func attach(owner_scene: Node, node: Node3D, copy: Node3D, r: float) -> Reflected:
	var me := Reflected.new()
	me.target = node; me.twin = copy; me.radius = r
	owner_scene.add_child(me)
	return me

func _ready() -> void:
	top_level = true
	add_child(twin)
	if not blob_mat:
		blob_mat = StandardMaterial3D.new()
		blob_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		blob_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		blob_mat.albedo_texture = load("res://assets/alley/shadow.png")
		blob_mat.render_priority = 1
	blob = MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2.ONE
	blob.mesh = q; blob.material_override = blob_mat
	add_child(blob)

func _process(_dt: float) -> void:
	var t := target.global_transform
	var p := t.origin
	var on_wood := target.is_visible_in_tree() and p.y > 0.0 and p.y < 2.0 and p.z > -PinDeck.DECK_END and p.z < 4.7 and (p.z > 0.0 or absf(p.x) < Lane.WIDTH / 2)
	twin.visible = on_wood
	twin.global_transform = Transform3D(Basis.from_scale(Vector3(1, -1, 1))) * t
	var h := clampf(p.y / (radius * 5.0), 0.0, 1.0)
	blob.visible = on_wood and h < 0.98
	var s := radius * (1.9 + 2.0 * h)
	blob.global_transform = Transform3D(Basis.from_scale(Vector3(s, 1, s)), Vector3(p.x, 0.0015, p.z))
	blob.transparency = clampf(0.25 + h * 0.75, 0.0, 1.0)
