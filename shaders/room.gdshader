shader_type spatial;
// Static room: vertex colour x baked light. Also used flipped, below the floor, as the reflection in the lanes.
render_mode unshaded, cull_back, shadows_disabled;
uniform sampler2D light : filter_linear_mipmap, repeat_disable;
uniform float exposure = 1.0;
uniform bool mirrored = false;
varying vec3 local;
varying vec3 wpos;
const float LANE_HALF = 0.52705;
const float PITCH = 1.784;
void vertex() { local = VERTEX; wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	if (mirrored) { if (local.y < 0.0005) discard; }
	else if (wpos.y < -0.001) { // do not show the gutters' sides through the see-through lane
		vec3 hit = mix(CAMERA_POSITION_WORLD, wpos, CAMERA_POSITION_WORLD.y / (CAMERA_POSITION_WORLD.y - wpos.y));
		float lx = hit.x - round(hit.x / PITCH) * PITCH;
		if (abs(lx) < LANE_HALF && hit.z < 0.0 && hit.z > -19.15) discard;
	}
	vec3 l = texture(light, UV2).rgb;
	if (local.y < 0.02 && wpos.z < -0.01 && wpos.z > -17.6) l = vec3(0.40, 0.375, 0.34); // gutters get too few atlas texels, so use their average light
	ALBEDO = pow(COLOR.rgb, vec3(0.8)) * (l * l * 4.0 + 0.03) * exposure;
}
