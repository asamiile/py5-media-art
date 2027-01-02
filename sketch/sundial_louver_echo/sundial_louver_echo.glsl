#ifdef GL_ES
precision highp float;
#endif

uniform vec2 resolution;
uniform float time;
uniform float phase;      // 0.0 .. 1.0 seamless 17s loop
uniform float seed;       // random per run
uniform vec3 baseAngles;  // random initial louver orientations per run
uniform vec3 baseFreqs;   // random architectural slat spacings per run

#include "noise.glsl"

const float PI = 3.14159265359;
const float TAU = 6.28318530718;

// Evaluate one architectural louver screen's light transmission in [0, 1]
// Soft physical solar penumbra + gentle perspective shear across the wall
float evalLouver(vec2 p, float angle, float freq, float drift, float duty, float penumbra) {
  float c = cos(angle);
  float s = sin(angle);
  // Subtle perspective convergence as if the louver screen sits slightly oblique to the wall
  float persp = 1.0 + 0.14 * (p.x * s - p.y * c);
  float coord = (p.x * c + p.y * s) * freq * persp + drift;

  // Periodic triangle-like slat profile with soft penumbra edges
  float w = 0.5 + 0.5 * cos(TAU * coord);
  return smoothstep(duty - penumbra, duty + penumbra, w);
}

// Compute 3-screen poly-rhythmic transmission (returns vec3(t1, t2, t3))
// Optional chromatic offset shifts the coordinate slightly for grazing solar dispersion
vec3 sampleScreens(vec2 p, float ph, float dispOffset) {
  // 2:3:5 poly-rhythmic drift & gentle slow pendulum tilt (seamless over ph in [0, 1))
  float a1 = baseAngles.x + 0.16 * sin(TAU * ph * 1.0 + seed * 0.3);
  float a2 = baseAngles.y + 0.14 * cos(TAU * ph * 1.0 + seed * 0.7 + 1.1);
  float a3 = baseAngles.z - 0.12 * sin(TAU * ph * 2.0 + seed * 1.1 + 2.4);

  // Slow, serene architectural slide (2, 3, 5 cycles? Use 1, 2, 3 slow slat-periods per 17s = < 0.2 Hz!)
  float d1 = ph * 2.0 + dispOffset * 0.018;
  float d2 = -ph * 3.0 - dispOffset * 0.022;
  float d3 = ph * 5.0 * 0.4 + dispOffset * 0.014; // 2.0 exact periods per loop!

  // Softness (penumbra) differs by distance of each louver screen from the wall:
  // Screen 1 is closest (sharpest edge), Screen 2 mid, Screen 3 farthest (softest penumbra)
  float t1 = evalLouver(p, a1, baseFreqs.x, d1, 0.46, 0.032);
  float t2 = evalLouver(p, a2, baseFreqs.y, d2, 0.48, 0.068);
  float t3 = evalLouver(p, a3, baseFreqs.z, d3, 0.52, 0.115);

  return vec3(t1, t2, t3);
}

// Map 3 screen transmissions to physical sunlit-ochre architectural wall color
vec3 shadeWall(vec3 t, vec3 wallCol, vec3 umberCol, vec3 plumCol, vec3 indigoCol, vec3 sunCol) {
  // Combined shadow depth (0 = full sunlight through all 3 screens, 3 = all 3 screens blocking)
  float lightCount = t.x + t.y + t.z;      // 0..3
  float directSun = t.x * t.y * t.z;       // 1 only where all 3 slits align

  // Smooth multi-layered shadow color ramp:
  // 0 light (3 shadows) -> Velvet Indigo-Black (#121322)
  // 1 light (2 shadows) -> Deep Mahogany-Plum (#3f1c24)
  // 2 light (1 shadow)  -> Roasted Umber (#8c5518)
  // 3 light (0 shadows) -> Sunlit Cadmium-Ochre wall (#d69e28) -> White-Gold solar slit (#fff6d8)
  vec3 c = indigoCol;
  c = mix(c, plumCol,  smoothstep(0.05, 1.05, lightCount));
  c = mix(c, umberCol, smoothstep(1.00, 2.05, lightCount));
  c = mix(c, wallCol,  smoothstep(1.95, 2.85, lightCount));

  // Crisp luminous solar beam where all 3 louver apertures align
  c = mix(c, sunCol, smoothstep(0.42, 0.92, directSun) * 0.78);
  return c;
}

void main() {
  vec2 uv01 = gl_FragCoord.xy / resolution.xy;
  vec2 p = (gl_FragCoord.xy - 0.5 * resolution.xy) / resolution.y;

  // Subtle architectural lime-plaster trowel micro-relief (breaks up flat CG look)
  vec2 wallP = p * 3.8 + seed * 0.37;
  float trowel = snoise(vec3(wallP * vec2(1.0, 2.4), 1.5)) * 0.55
               + snoise(vec3(wallP * vec2(3.2, 1.1) + 4.2, 3.8)) * 0.45;
  float finePlaster = snoise(vec3(gl_FragCoord.xy * 0.045 + seed, 7.1));

  // Slight physical wall illumination gradient (warmer sunlit upper-left, deeper lower-right)
  float wallGrad = clamp(0.55 + 0.32 * (0.5 - uv01.x) + 0.25 * (uv01.y - 0.5), 0.25, 1.0);
  float plasterMod = 1.0 + trowel * 0.045 + finePlaster * 0.022;

  // Architectural Palette
  vec3 wallCol   = vec3(0.840, 0.620, 0.158) * (0.86 + 0.22 * wallGrad) * plasterMod; // #d69e28 Cadmium Ochre
  vec3 sunCol    = vec3(1.000, 0.965, 0.845) * plasterMod;                            // #fff6d8 White-Gold Sun
  vec3 umberCol  = vec3(0.545, 0.328, 0.095) * plasterMod;                            // #8c5518 Roasted Umber
  vec3 plumCol   = vec3(0.248, 0.108, 0.142) * plasterMod;                            // #3f1c24 Mahogany-Plum
  vec3 indigoCol = vec3(0.072, 0.076, 0.138) * plasterMod;                            // #121322 Velvet Indigo

  // Chromatic grazing dispersion along louver shadow edges (R, G, B sample at tiny offset)
  vec3 tR = sampleScreens(p, phase,  1.0);
  vec3 tG = sampleScreens(p, phase,  0.0);
  vec3 tB = sampleScreens(p, phase, -1.0);

  vec3 colR = shadeWall(tR, wallCol, umberCol, plumCol, indigoCol, sunCol);
  vec3 colG = shadeWall(tG, wallCol, umberCol, plumCol, indigoCol, sunCol);
  vec3 colB = shadeWall(tB, wallCol, umberCol, plumCol, indigoCol, sunCol);

  vec3 col = vec3(colR.r, colG.g, colB.b);

  // Subtle ambient bounce light in deep shadow corners so dark areas stay velvety, never dead
  col += vec3(0.018, 0.012, 0.006) * (1.0 - tG.x * tG.y * tG.z);

  // Very gentle optical edge falloff
  vec2 cDist = (uv01 - 0.5) * vec2(1.0, 0.82);
  float vig = 1.0 - 0.14 * smoothstep(0.32, 0.85, length(cDist));
  col *= vig;

  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
