// Sunlit plaster city: exact grid traversal of a periodic height map, soft sun, one-bounce sky light.
#ifdef GL_ES
precision highp float;
#endif

uniform vec2 resolution;
uniform float time;
uniform sampler2D cityTex;   // R height*8, G phase, B material*40 + amplitude
uniform float tile;          // cells per period
uniform float phase;         // 0..1 over the whole loop
uniform vec2 origin;
uniform float seed;

const float TAU = 6.28318530718;
const float HMAX = 20.0;

vec3 cellRaw(vec2 c) {
    return floor(textureLod(cityTex, (mod(c, tile) + 0.5) / tile, 0.0).rgb * 255.0 + 0.5);
}
float cellHeight(vec3 r) {
    float amp = mod(r.b, 40.0) / 16.0;
    return r.r / 8.0 + amp * (0.5 + 0.5 * sin(TAU * (phase + r.g / 255.0)));
}
float material(vec3 r) { return floor(r.b / 40.0); }

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

vec3 paint(float m) {
    if (m < 0.5) return vec3(0.900, 0.855, 0.775);   // alabaster plaster
    if (m < 1.5) return vec3(0.830, 0.560, 0.190);   // ochre
    if (m < 2.5) return vec3(0.760, 0.300, 0.175);   // terracotta
    if (m < 3.5) return vec3(0.660, 0.730, 0.620);   // sage
    return vec3(0.200, 0.300, 0.330);                // slate water
}

// Walks the cells under a ray. Returns the distance, or -1 when it leaves the city upward.
float trace(vec3 ro, vec3 rd, int steps, out vec3 n, out vec3 hit, out vec3 before) {
    n = vec3(0.0); hit = vec3(0.0);
    float t = 0.0;
    if (ro.z > HMAX) {
        if (rd.z >= 0.0) return -1.0;
        t = (HMAX - ro.z) / rd.z;
    }
    vec2 p = ro.xy + rd.xy * t;
    vec2 c = floor(p), s = sign(rd.xy);
    vec2 inv = 1.0 / max(abs(rd.xy), vec2(1e-6));
    vec2 side = t + (s * (c - p) + 0.5 * s + 0.5) * inv;
    before = cellRaw(c);
    for (int i = 0; i < steps; i++) {
        vec3 r = cellRaw(c);
        float h = cellHeight(r);
        if (ro.z + rd.z * t < h - 1e-4 && i > 0) { hit = r; return t; }
        float tn = min(side.x, side.y);
        if (rd.z < 0.0) {
            float tt = (h - ro.z) / rd.z;
            if (tt >= t - 1e-4 && tt <= tn) { n = vec3(0, 0, 1); hit = r; return tt; }
        } else if (ro.z + rd.z * tn > HMAX) return -1.0;
        before = r;
        t = tn;
        if (side.x < side.y) { side.x += inv.x; c.x += s.x; n = vec3(-s.x, 0, 0); }
        else                 { side.y += inv.y; c.y += s.y; n = vec3(0, -s.y, 0); }
    }
    return -1.0;
}

vec3 sky(vec3 d) { return mix(vec3(0.93, 0.87, 0.77), vec3(0.66, 0.82, 0.98), clamp(d.z * 1.2, 0.0, 1.0)); }

// Painted interiors: a wall takes the color of the floor it faces.
vec3 surface(vec3 n, vec3 hit, vec3 before) {
    float m = material(hit);
    if (n.z < 0.5 && m < 3.5) {
        float mb = material(before);
        if (mb > 0.5 && mb < 3.5) m = mb;
    }
    return paint(m);
}

vec3 shade(vec3 ro, vec3 rd, vec3 sun, vec3 su, vec3 sv, int sunRays, int skyRays) {
    vec3 n, hit, before;
    float t = trace(ro, rd, 170, n, hit, before);
    if (t < 0.0) return sky(rd);
    vec3 p = ro + rd * t;
    vec3 base = surface(n, hit, before);
    bool water = material(hit) > 3.5 && n.z > 0.5;

    // Coordinates on the surface, so the grain belongs to the plaster and travels with it.
    vec2 uv = n.z > 0.5 ? p.xy : (abs(n.x) > 0.5 ? p.yz : p.xz);
    vec2 wrapped = mod(uv, tile);
    float tone = (hash(vec2(hit.g, hit.r) + seed) - 0.5) * 0.07;
    float trowel = vnoise(wrapped * vec2(1.3, 3.1)) * 0.6 + vnoise(wrapped * 7.0) * 0.4;
    vec2 g = floor(wrapped * 22.0);

    vec3 q = p + n * 0.004;
    float lit = 0.0, nl = max(dot(n, sun), 0.0);
    vec3 a, b, c;
    if (nl > 0.0) {
        for (int i = 0; i < sunRays; i++) {
            float fi = float(i);
            float r = sqrt((fi + hash(g + fi * 7.1)) / float(sunRays)), th = TAU * (fi * 0.618 + hash(g + 3.7));
            vec3 d = normalize(sun + (su * cos(th) + sv * sin(th)) * r * 0.045);
            if (trace(q, d, 70, a, b, c) < 0.0) lit += 1.0;
        }
        lit /= float(sunRays);
    }

    vec3 tx = n.z > 0.5 ? vec3(1, 0, 0) : vec3(0, 0, 1), ty = cross(n, tx);
    vec3 amb = vec3(0.0);
    for (int i = 0; i < skyRays; i++) {
        float fi = float(i);
        float u = (fi + hash(g + fi * 3.3 + 11.0)) / float(skyRays), th = TAU * (fi * 0.618 + hash(g + 19.3));
        vec3 d = normalize((tx * cos(th) + ty * sin(th)) * sqrt(u) + n * sqrt(1.0 - u));
        float tb = trace(q, d, 26, a, b, c);
        if (tb < 0.0) amb += sky(d);
        else amb += surface(a, b, c) * (0.20 + 0.42 * max(dot(a, sun), 0.0)) * vec3(1.0, 0.95, 0.88);
    }
    amb /= float(skyRays);

    vec3 col;
    if (water) {
        vec2 w = vec2(vnoise(wrapped * 1.6 + 40.0 + 2.0 * vec2(cos(TAU * phase), sin(TAU * phase))), vnoise(wrapped * 1.6 + 2.0 * vec2(sin(TAU * phase), cos(TAU * phase)))) - 0.5;
        vec3 wn = normalize(vec3(w * 0.10, 1.0));
        vec3 rr = reflect(rd, wn);
        float tr = trace(q, rr, 50, a, b, c);
        vec3 refl = tr < 0.0 ? sky(rr) : surface(a, b, c) * (0.38 + 0.7 * max(dot(a, sun), 0.0));
        float f = 0.25 + 0.75 * pow(1.0 - max(dot(-rd, wn), 0.0), 3.0);
        col = mix(base * (amb * 0.7 + lit * nl * 0.5), refl, f);
    } else {
        base *= 1.0 + tone + (trowel - 0.5) * 0.075;
        col = base * (amb * 0.90 + vec3(1.0, 0.86, 0.66) * nl * lit * 0.95);
        if (n.z > 0.5) {  // worn, light-catching arrises
            vec2 f = fract(p.xy), cc = floor(p.xy);
            vec2 o = vec2(f.x < 0.5 ? -1.0 : 1.0, f.y < 0.5 ? -1.0 : 1.0);
            vec2 e = 0.5 - abs(f - 0.5);
            float k = 0.0;
            if (e.x < 0.09 && cellHeight(cellRaw(cc + vec2(o.x, 0))) < p.z - 0.3) k = 1.0 - e.x / 0.09;
            if (e.y < 0.09 && cellHeight(cellRaw(cc + vec2(0, o.y))) < p.z - 0.3) k = max(k, 1.0 - e.y / 0.09);
            col *= 1.0 + 0.13 * k;
        }
    }
    float haze = smoothstep(95.0, 190.0, t);
    return mix(col, vec3(0.915, 0.885, 0.825), haze * 0.75);
}

void main() {
    float a = TAU * phase;
    float yaw = 0.62 + 0.13 * sin(a), pitch = 0.80 + 0.09 * cos(a + 0.6), dist = 92.0 - 13.0 * cos(a);
    vec3 target = vec3(origin + vec2(tile * phase, 0.0), 4.0);
    vec3 fwd = normalize(vec3(cos(yaw) * cos(pitch), sin(yaw) * cos(pitch), -sin(pitch)));
    vec3 right = normalize(cross(fwd, vec3(0, 0, 1))), up = cross(right, fwd);
    vec3 ro = target - fwd * dist;

    float az = 2.45 + 0.42 * sin(a + 1.0), el = 0.66 + 0.10 * cos(a);
    vec3 sun = vec3(cos(az) * cos(el), sin(az) * cos(el), sin(el));
    vec3 su = normalize(cross(sun, vec3(0, 0, 1))), sv = cross(su, sun);

    vec3 col = vec3(0.0);
    for (int i = 0; i < 2; i++) {
        vec2 j = i == 0 ? vec2(-0.25, 0.25) : vec2(0.25, -0.25);
        vec2 uv = (gl_FragCoord.xy + j - 0.5 * resolution) / resolution.y;
        vec3 rd = normalize(fwd * 1.75 + right * uv.x + up * uv.y);
        col += shade(ro, rd, sun, su, sv, 8, 14);
    }
    col *= 0.5;
    col = col * 1.08;
    col = col / (1.0 + max(col - 0.72, 0.0) * 0.55);       // soft shoulder keeps plaster below white
    gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
