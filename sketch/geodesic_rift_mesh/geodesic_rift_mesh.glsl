#ifdef GL_ES
precision highp float;
#endif

uniform vec2 resolution;
uniform float time;
uniform float progress;   // 0.0 .. 1.0 across 19s 4-act evolution
uniform float seed;       // random per run
uniform vec4 pole0;       // (x, y, weight, phase)
uniform vec4 pole1;
uniform vec4 pole2;
uniform vec4 pole3;
uniform vec4 pole4;

#include "noise.glsl"

const float PI = 3.14159265359;
const float TAU = 6.28318530718;

float actCurve(float t, float a, float b, float c, float d) {
  return smoothstep(a, b, t) * (1.0 - smoothstep(c, d, t));
}

// Conformal metric distortion around 5 moving Riemannian curvature poles
vec2 conformalWarp(vec2 p, float t, float energy) {
  vec4 poles[5];
  poles[0] = pole0;
  poles[1] = pole1;
  poles[2] = pole2;
  poles[3] = pole3;
  poles[4] = pole4;

  vec2 disp = vec2(0.0);
  for (int i = 0; i < 5; i++) {
    vec2 d = p - poles[i].xy;
    float r2 = dot(d, d) + 0.045;
    // Swirl + radial conformal lensing around each topological pole
    float w = poles[i].z * (0.45 + 0.55 * energy);
    vec2 swirl = vec2(-d.y, d.x);
    disp += (d * 0.12 + swirl * 0.16 * poles[i].w) * (w / r2);
  }
  return p + disp * 0.22;
}

void main() {
  vec2 uv01 = gl_FragCoord.xy / resolution.xy;
  vec2 p = (gl_FragCoord.xy - 0.5 * resolution.xy) / resolution.y;
  float aspect = resolution.x / resolution.y;
  float halfW = 0.5 * aspect;

  float t = progress;
  // 4-act temporal envelopes (frame 1 already active and legible!)
  float reach = 0.58 + 0.48 * smoothstep(0.0, 0.42, t) - 0.12 * smoothstep(0.76, 1.0, t);
  float riftGlow = 0.42 + 0.58 * actCurve(t, 0.14, 0.42, 0.72, 0.96);
  float poleEnergy = 0.35 + 0.65 * actCurve(t, 0.22, 0.55, 0.78, 0.98);

  // Conformal warped metric space
  vec2 q = conformalWarp(p, t, poleEnergy);

  // 14 boundary-anchored Riemannian nuclei distributed along all 4 outer edges + 4 interior duals
  float d1 = 1e6;
  float d2 = 1e6;
  float d3 = 1e6;
  float id1 = 0.0;

  for (int i = 0; i < 14; i++) {
    float fi = float(i);
    float s = fi / 14.0;
    vec2 nuc;
    // Place seeds along top, bottom, left, and right margins moving gently along the boundary
    if (i < 4) {
      float u = -halfW + (float(i) + 0.5) * (aspect / 4.0) + 0.12 * sin(t * TAU + fi * 1.7 + seed);
      nuc = vec2(u, 0.54 - 0.16 * reach);
    } else if (i < 8) {
      float u = -halfW + (float(i - 4) + 0.5) * (aspect / 4.0) - 0.12 * cos(t * TAU + fi * 1.3 + seed);
      nuc = vec2(u, -0.54 + 0.16 * reach);
    } else if (i < 11) {
      float v = -0.36 + float(i - 8) * 0.36 + 0.09 * sin(t * TAU * 1.0 + fi * 2.1 + seed);
      nuc = vec2(-halfW + 0.18 * reach, v);
    } else {
      float v = -0.36 + float(i - 11) * 0.36 - 0.09 * cos(t * TAU * 1.0 + fi * 1.9 + seed);
      nuc = vec2(halfW - 0.18 * reach, v);
    }

    // Power-diagram (Laguerre) additive weight oscillates smoothly to trigger T1 topological flips
    float powerW = 0.055 * sin(t * TAU + fi * 1.37 + seed * 0.5) * poleEnergy;
    float dist = length(q - nuc) + powerW;

    if (dist < d1) {
      d3 = d2;
      d2 = d1;
      d1 = dist;
      id1 = fi;
    } else if (dist < d2) {
      d3 = d2;
      d2 = dist;
    } else if (dist < d3) {
      d3 = dist;
    }
  }

  // Medial-axis Voronoi-Power rift distance (0 right on the collision ridge between two fronts)
  float edgeDist = d2 - d1;
  // Triple-junction topological vertex proximity
  float vertexDist = d3 - d1;

  // Rich Saturated Color Field Background: Deep Imperial Lapis-Ultramarine (#0e1f5c) to Cerulean (#163c7a)
  float grad = clamp(0.45 + 0.35 * (1.0 - length(p * vec2(0.7, 1.0))) + 0.20 * uv01.y, 0.0, 1.0);
  float grain = snoise(vec3(p * 4.5 + seed * 0.2, t * 0.35));
  vec3 lapisDeep = vec3(0.052, 0.115, 0.345);  // #0d1d58 Deep Imperial Ultramarine
  vec3 cerulean  = vec3(0.092, 0.245, 0.485);  // #173e7c Rich Cerulean
  vec3 tealDepth = vec3(0.068, 0.295, 0.445);  // #114b71 Deep Aegean Teal

  vec3 col = mix(lapisDeep, cerulean, grad);
  col = mix(col, tealDepth, smoothstep(-0.3, 0.7, grain) * 0.38);

  // Subtle concentric Riemannian geodesic wavefront rings inside each boundary basin
  float waveFreq = 26.0;
  float wavePhase = d1 * waveFreq - t * TAU * 3.0;
  float rings = pow(0.5 + 0.5 * cos(wavePhase), 5.0);
  float ringFade = exp(-d1 * 2.4) * smoothstep(0.008, 0.045, edgeDist);
  col += vec3(0.18, 0.48, 0.72) * rings * ringFade * 0.34;

  // Subtle tonal shading inside cells so each topological polygon has architectural depth
  float cellTint = 0.5 + 0.5 * sin(id1 * 2.3 + seed);
  col *= mix(0.88, 1.12, cellTint * smoothstep(0.0, 0.18, edgeDist));

  // Primary Voronoi-Power Collision Rifts: Cinnabar-Coral (#f05c38) halo + Marigold-Gold (#f6be3c) core
  float riftHalo = exp(-edgeDist * 18.0) * (0.45 + 0.55 * riftGlow);
  float riftCore = smoothstep(0.016, 0.0025, edgeDist) * (0.65 + 0.35 * riftGlow);
  float riftHot  = smoothstep(0.0055, 0.001, edgeDist) * riftGlow;

  vec3 coralCol = vec3(0.941, 0.361, 0.220);   // #f05c38 Cinnabar-Coral
  vec3 goldCol  = vec3(0.965, 0.745, 0.235);   // #f6be3c Marigold-Gold
  vec3 pearlCol = vec3(0.973, 0.953, 0.910);   // #f8f3e8 Warm Pearl

  col += coralCol * riftHalo * 0.52;
  col = mix(col, goldCol, clamp(riftCore * 0.85, 0.0, 0.85));
  col += pearlCol * riftHot * 0.75;

  // Luminous triple-junction nodes where 3 boundary fronts collide in open space
  float nodeGlow = exp(-vertexDist * 24.0) * riftGlow;
  float nodeCore = smoothstep(0.022, 0.005, vertexDist) * riftGlow;
  col += goldCol * nodeGlow * 0.65 + pearlCol * nodeCore * 0.85;

  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
