shader_type spatial;
// Coated wood drawn as a see-through skin over a mirrored room. Opacity follows Fresnel, so it is wood at your feet and mirror far away.
render_mode unshaded, blend_mix, depth_draw_opaque, cull_back, shadows_disabled;
uniform sampler2D lane_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D approach_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D light : filter_linear_mipmap, repeat_disable;
uniform float exposure = 1.0;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float tri(vec2 p, vec2 size) { // arrow pointing down-lane
	float w = size.x * (1.0 - clamp(p.y / size.y, 0.0, 1.0));
	float e = fwidth(p.x) + 1e-4;
	return smoothstep(w + e, w - e, abs(p.x)) * step(0.0, p.y) * step(p.y, size.y);
}
void fragment() {
	float d = -wpos.z;
	vec2 uv = vec2(UV.x, d / 3.0);
	vec3 c;
	float gloss = 1.0;
	if (d < 0.0) { c = texture(approach_tex, uv).rgb; gloss = 0.55; }
	else {
		c = texture(lane_tex, uv).rgb;
		float b = UV.x * 39.0;
		float mark = 0.0;
		for (int i = 1; i <= 7; i++) mark = max(mark, tri(vec2(b - (float(i) * 5.0 - 0.5), d - (4.85 - 0.26 * abs(float(i) - 4.0))), vec2(0.55, 0.16)));
		c = mix(c, vec3(0.12, 0.05, 0.03), mark * 0.9);
	}
	float bd = UV.x * 39.0;
	float dots = 0.0;
	float from_edge = min(bd, 39.0 - bd);
	for (int i = 0; i < 5; i++) {
		float n = float[](2.5, 4.5, 7.5, 10.5, 13.5)[i];
		vec2 q = vec2((from_edge - n) * 0.027, 0.0);
		dots = max(dots, smoothstep(0.011, 0.009, length(vec2(q.x, d - 2.13))));
		dots = max(dots, smoothstep(0.013, 0.011, length(vec2(q.x, d + 3.66))) * step(4.0, n));
		dots = max(dots, smoothstep(0.013, 0.011, length(vec2(q.x, d + 0.09))) * step(4.0, n));
	}
	c = mix(c, vec3(0.05, 0.03, 0.02), dots * 0.9);
	vec3 l = texture(light, UV2).rgb;
	float ndv = clamp(dot(normalize(CAMERA_POSITION_WORLD - wpos), vec3(0.0, 1.0, 0.0)), 0.0, 1.0);
	float f = (0.04 + 0.96 * pow(1.0 - ndv, 5.0)) * gloss;
	ALBEDO = c * l * l * 4.0 * exposure;
	ALPHA = 1.0 - f;
}
