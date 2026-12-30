class_name Alley
extends Node3D
## Loads the baked room, its reflection copy, the lane surface, masking art and lighting for moving objects.
const EXPOSURE := 1.9
var env: Environment

func _ready() -> void:
	var src: Node = load("res://assets/alley/alley.glb").instantiate()
	var meshes := {}
	for m in src.find_children("*", "MeshInstance3D", true, false): meshes[str(m.name)] = m.mesh
	src.free()
	var light := load("res://assets/alley/room_light.png")
	for mirrored in [false, true]:
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/room.gdshader")
		mat.set_shader_parameter("light", light)
		mat.set_shader_parameter("exposure", EXPOSURE * (0.92 if mirrored else 1.0))
		mat.set_shader_parameter("mirrored", mirrored)
		var root := Node3D.new()
		if mirrored: root.scale.y = -1.0
		add_child(root)
		_mesh(root, meshes.room, mat)
		var g := _mesh(root, meshes.glow, null)
		for i in g.mesh.get_surface_count():
			var gm := StandardMaterial3D.new()
			gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			var c: Color = g.mesh.surface_get_material(i).emission
			gm.albedo_color = Color(c.r * 3.0, c.g * 3.0, c.b * 3.0)
			gm.cull_mode = BaseMaterial3D.CULL_DISABLED
			g.set_surface_override_material(i, gm)
		var art := QuadMesh.new()
		art.size = Vector2(10.1, 1.0)
		var am := StandardMaterial3D.new()
		am.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		am.albedo_texture = load("res://assets/alley/masking.png")
		am.albedo_color = Color(1.1, 1.1, 1.1)
		am.cull_mode = BaseMaterial3D.CULL_DISABLED
		am.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		_mesh(root, art, am).position = Vector3(0, 1.12, -(Lane.LENGTH - 0.626))
	var lm := ShaderMaterial.new()
	lm.shader = load("res://shaders/lane.gdshader")
	lm.set_shader_parameter("lane_tex", load("res://assets/alley/lane.png"))
	lm.set_shader_parameter("approach_tex", load("res://assets/alley/approach.png"))
	lm.set_shader_parameter("light", load("res://assets/alley/wood_light.png"))
	lm.set_shader_parameter("exposure", EXPOSURE)
	_mesh(self, meshes.wood, lm)

	env = Environment.new()
	var sky := Sky.new()
	var pano := PanoramaSkyMaterial.new()
	pano.panorama = load("res://assets/alley/pano.hdr")
	pano.energy_multiplier = 3.2
	sky.sky_material = pano
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.sky = sky
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.ambient_light_energy = 1.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var deck := OmniLight3D.new() # the bright pin deck, for the moving pins only
	deck.position = Vector3(0, 1.0, -(Lane.LENGTH - 0.75))
	deck.omni_range = 3.0
	deck.omni_attenuation = 0.7
	deck.light_energy = 2.4
	deck.light_color = Color(1, 0.97, 0.92)
	add_child(deck)

func _mesh(parent: Node, mesh: Mesh, mat: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = mesh
	if mat: m.material_override = mat
	parent.add_child(m)
	return m
