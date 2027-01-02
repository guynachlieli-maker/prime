// The eye of Deus: a blue and gold iris in a whirl of liquid metal. Original work, drawn from numbers only.
uniform vec2 size;
uniform float time, level, lids, pupil, splash, mood, whirl;
uniform vec2 look;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
    float sum = 0.0, part = 0.5;
    for (int i = 0; i < 4; i++) { sum += part * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; part *= 0.5; }
    return sum;
}
float melt(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }

// How far a point is from the metal. Below zero is inside it.
float metal(vec2 p) {
    float r = length(p), a = atan(p.y, p.x);
    vec2 turn = vec2(cos(a + whirl + r * 2.2), sin(a + whirl + r * 2.2));
    float wave = fbm(turn * 1.7 + time * 0.16) - 0.47;
    float fine = noise(turn * 5.0 - time * 0.35) - 0.5;
    float ring = abs(r - 0.52 - wave * (0.16 + level * 0.14 + splash * 0.10)) - (0.060 + fine * 0.030 + wave * 0.055 + level * 0.015);
    float all = ring;
    for (int i = 0; i < 13; i++) {
        float n = float(i), way = n * 2.399 + whirl * (0.55 + 0.3 * hash(vec2(n, 2.0))) + 0.4 * sin(time * 0.3 + n);
        float beat = fract(time * (0.07 + 0.06 * hash(vec2(n, 5.0))) + hash(vec2(n, 9.0)));
        float far = 0.56 + (0.10 + 0.20 * hash(vec2(n, 3.0)) + 0.22 * splash + 0.10 * level) * sin(beat * 3.14159);
        float big = (0.010 + 0.030 * hash(vec2(n, 7.0))) * (1.0 - 0.45 * sin(beat * 3.14159)) * (1.0 + 0.7 * splash);
        all = melt(all, length(p - far * vec2(cos(way), sin(way))) - big, 0.055);
    }
    return all;
}

// A dark studio with a few long lamps, seen in the metal.
vec3 studio(vec3 way) {
    float up = way.y * 0.5 + 0.5;
    vec3 sky = mix(vec3(0.012, 0.016, 0.028), vec3(0.40, 0.47, 0.58), smoothstep(0.15, 0.95, up));
    sky += vec3(0.95, 1.0, 1.08) * smoothstep(0.045, 0.0, abs(way.y - 0.42 - 0.12 * way.x)) * 1.1;
    sky += vec3(0.85, 0.95, 1.10) * smoothstep(0.10, 0.0, abs(way.x + 0.55)) * smoothstep(-0.3, 0.5, way.y) * 0.9;
    sky += vec3(0.05, 0.28, 0.75) * smoothstep(0.35, 0.0, abs(way.y + 0.45)) * 0.9;
    sky += vec3(0.50, 0.36, 0.14) * smoothstep(0.16, 0.0, abs(way.x - 0.62)) * 0.45;
    return sky;
}

vec3 iris(vec2 p, float black, vec3 cool, vec3 warm) {
    float r = length(p) / 0.42, a = atan(p.y, p.x);
    vec2 dir = vec2(cos(a), sin(a));
    float pull = 1.0 - black;
    float in01 = clamp((r - black) / max(pull, 0.01), 0.0, 1.0);
    float threads = fbm(dir * 13.0 + vec2(in01 * 1.1, -in01 * 0.7));
    float sharp = pow(noise(dir * 34.0 + in01 * 1.5), 2.0) * 0.8 + pow(noise(dir * 62.0 + 7.0 - in01), 3.0) * 0.7;
    float petals = fbm(dir * 5.0 + 3.0) * 0.55 - 0.12;
    vec3 tone = mix(warm, cool, smoothstep(petals - 0.04, 0.38 + petals, in01));
    tone = mix(tone, cool * 0.55 + vec3(0.0, 0.02, 0.10), smoothstep(0.55, 0.95, in01));
    tone *= 0.35 + 1.15 * threads + 0.95 * sharp;
    float crypt = smoothstep(0.62, 0.72, fbm(dir * 7.0 + in01 * 2.6));
    tone *= 1.0 - 0.45 * crypt * smoothstep(0.1, 0.4, in01);
    tone += vec3(0.15, 0.45, 0.95) * pow(max(0.0, 1.0 - abs(in01 - 0.40 - petals) * 4.0), 2.0) * (0.22 + 0.9 * level);
    tone *= 1.0 - smoothstep(0.80, 1.02, r) * 0.93;              // The dark rim.
    tone *= smoothstep(black - 0.015, black + 0.055, r);          // The pupil.
    return tone;
}

void main() {
    vec2 p = (gl_FragCoord.xy * 2.0 - size) / min(size.x, size.y);
    float r = length(p);
    vec3 cool = mix(vec3(0.10, 0.46, 1.10), mix(vec3(0.95, 0.20, 0.10), vec3(0.62, 0.28, 1.05), clamp(mood - 1.0, 0.0, 1.0)), clamp(mood, 0.0, 1.0));
    vec3 warm = mix(vec3(0.60, 0.56, 0.20), vec3(1.0, 0.62, 0.25), clamp(mood, 0.0, 1.0));
    vec3 color = vec3(0.0);
    float cover = 0.0;

    // Light that falls around the eye.
    float halo = exp(-max(r - 0.42, 0.0) * 5.2) * smoothstep(1.0, 0.72, r);
    color += cool * halo * (0.20 + 0.45 * level + 0.25 * splash);
    cover = halo * 0.55;

    // The ball of the eye.
    float ball = smoothstep(0.475, 0.465, r);
    if (ball > 0.0) {
        vec2 q = p - look * (0.10 + 0.05 * (1.0 - r));
        vec3 inside = iris(q, clamp(pupil, 0.12, 0.72), cool, warm);
        float dome = sqrt(max(0.0, 1.0 - r * r / 0.2256));
        inside *= 0.42 + 0.72 * dome;
        inside += vec3(0.01, 0.02, 0.05);
        vec2 w = p - vec2(-0.135, 0.165) - look * 0.03;
        float lamp = smoothstep(0.060, 0.030, length(w * vec2(1.0, 1.5)) + 0.02 * noise(p * 20.0));
        inside += vec3(0.92, 0.97, 1.0) * lamp * 0.95;
        inside += vec3(0.5, 0.7, 1.0) * smoothstep(0.030, 0.0, length(p - vec2(0.15, -0.17) - look * 0.03)) * 0.5;
        inside += cool * pow(1.0 - dome, 3.0) * 0.25;
        color = mix(color, inside, ball);
        cover = max(cover, ball);
    }

    // Lids of the same metal close over it.
    float d = metal(p);
    float gap = 0.47 * lids * sqrt(max(0.0, 1.0 - p.x * p.x / 0.24)) + 0.02 * (noise(vec2(p.x * 7.0, time * 0.7)) - 0.5) - 0.03 * (1.0 - lids);
    float lid = max(r - 0.50, gap - abs(p.y));
    if (lids < 0.985) d = melt(d, lid, 0.05);
    float body = smoothstep(0.006, -0.006, d);
    if (body > 0.0) {
        float e = 0.006;
        vec2 slope = vec2(metal(p + vec2(e, 0.0)) - metal(p - vec2(e, 0.0)), metal(p + vec2(0.0, e)) - metal(p - vec2(0.0, e))) / (2.0 * e);
        if (lids < 0.985 && lid < metal(p)) slope = vec2(p.x * 1.5, p.y * 2.6 - sign(p.y) * 0.5) + 2.6 * vec2(fbm(vec2(p.x * 2.0, p.y * 6.0) + time * 0.25) - 0.47, fbm(vec2(p.x * 2.0 + 5.0, p.y * 7.0) - time * 0.25) - 0.47);
        float deep = clamp(-d / 0.065, 0.0, 1.0);
        float ripple = fbm(p * 7.0 + vec2(time * 0.22, -whirl)) - 0.47;
        vec3 face = normalize(vec3(slope * (1.12 - deep * (lids < 0.985 && lid < 0.0 ? 0.35 : 1.0)) + ripple * 0.55, 0.30 + deep * 0.85));
        vec3 back = reflect(vec3(0.0, 0.0, -1.0), face);
        vec3 shine = studio(back) * (0.75 + 0.5 * deep);
        shine += cool * (0.16 + 0.55 * level) * pow(1.0 - clamp(face.z, 0.0, 1.0), 1.6);
        shine += cool * 0.55 * smoothstep(0.62, 0.42, r) * (0.35 + level);  // The iris lights the metal from inside.
        shine += vec3(1.0) * pow(max(0.0, dot(face, normalize(vec3(-0.4, 0.65, 0.65)))), 42.0) * 0.95;
        color = mix(color, shine, body);
        cover = max(cover, body);
    }
    color = color / (1.0 + max(max(color.r, color.g), color.b) * 0.22) * 1.12;
    float edge = smoothstep(1.0, 0.86, r);
    gl_FragColor = vec4(color * edge, clamp(cover, 0.0, 1.0) * edge);
}
