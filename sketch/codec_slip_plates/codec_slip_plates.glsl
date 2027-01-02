#ifdef GL_ES
precision highp float;
#endif

uniform vec2 resolution;
uniform float time;
uniform float phase;       // 0.0 .. 1.0 seamless loop phase
uniform float seed;        // random per run
uniform float waveAngle;   // random slight angle variation per run
uniform vec2 baseMisregT;  // subtle base press misregistration for Teal
uniform vec2 baseMisregC;  // subtle base press misregistration for Coral

#include "noise.glsl"

const float PI = 3.14159265359;
const float TAU = 6.28318530718;

// Fast, high-quality hash functions (grid-free, seeded)
float hash21(vec2 p) {
  p = fract(p * vec2(234.34, 435.345) + seed * 0.137);
  p += dot(p, p + 34.23);
  return fract(p.x * p.y);
}

vec2 hash22(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973) + seed * 0.073);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.xx + p3.yz) * p3.zy);
}

// Smooth periodic wavefront pulse (sharp leading edge, gentle trailing wake)
float wavefrontPulse(float x) {
  float f = fract(x);
  // Rise quickly from 0..0.18, decay smoothly 0.18..0.85
  float rise = smoothstep(0.0, 0.16, f);
  float decay = 1.0 - smoothstep(0.16, 0.78, f);
  return rise * decay;
}

// Evaluate the traveling synchronization wavefront field at normalized canvas coords p (in [0..16, 0..9])
// Returns: x = primary intensity, y = secondary intensity, z = combined energy, w = signed shear
vec4 evalWavefront(vec2 p, float ph) {
  float ca = cos(waveAngle);
  float sa = sin(waveAngle);
  vec2 d1 = vec2(ca, sa);
  vec2 d2 = vec2(-sa * 0.65 - 0.35, ca * 0.85);
  d2 = normalize(d2);

  // Subtle organic curvature in the traveling front (periodic in ph)
  float bend = 0.22 * sin(dot(p, vec2(-d1.y, d1.x)) * 0.42 + TAU * ph + seed * 0.5)
             + 0.12 * cos(dot(p, vec2(-d1.y, d1.x)) * 0.85 - TAU * ph);

  // Primary diagonal compression wavefront (2 sweeping fronts per 18s loop)
  float coord1 = dot(p, d1) * 0.095 + bend * 0.15 - ph * 2.0;
  float w1 = wavefrontPulse(coord1);

  // Secondary cross-sweeping tracking wavefront (1 sweep per 18s loop)
  float coord2 = dot(p, d2) * 0.115 - ph * 1.0 + 0.37;
  float w2 = wavefrontPulse(coord2) * 0.75;

  float energy = clamp(w1 + w2 * 0.65, 0.0, 1.0);
  float shear = (w1 - 0.45 * w2);
  return vec4(w1, w2, energy, shear);
}

// Compute block-quantized motion vector for a given cell center
vec2 blockMotionVector(vec2 cellCenter, float ph, vec4 wf) {
  float ca = cos(waveAngle);
  float sa = sin(waveAngle);
  vec2 d1 = vec2(ca, sa);
  vec2 perp = vec2(-sa, ca);

  vec2 h = hash22(floor(cellCenter * 2.0) + 17.3);
  float dirSign = (h.x > 0.32) ? 1.0 : -0.6;
  float lateral = (h.y - 0.5) * 0.65;

  // Motion vector grows strongly inside the traveling wavefront
  float mag = (0.08 + 0.52 * wf.z) * dirSign;
  // Smooth periodic drift
  float drift = 0.18 * sin(TAU * ph + h.x * TAU);
  return (d1 * (mag + drift) + perp * lateral * wf.z);
}

// Evaluate one cell's DCT / codec graphic ink density in [0, 1]
// channelId: 0 = Indigo (key/luma), 1 = Teal (Cb), 2 = Coral (Cr)
float evalCellPattern(vec2 localUV, vec2 cellId, float scaleLvl, float ph, vec4 wf, int channelId) {
  vec2 rnd = hash22(cellId + vec2(scaleLvl * 19.7, 3.1));
  float rnd3 = hash21(cellId * 1.73 + vec2(7.4, scaleLvl * 11.3));
  float rnd4 = hash21(cellId * 2.91 + vec2(31.2, 5.8));

  // Assign each channel a slightly different role so the 3 plates form true graphic overprints
  // Not every cell prints all 3 inks -> creates rich color variety + breathing paper negative space
  float chMask = 1.0;
  if (channelId == 0) {
    // Indigo: structural key plate (~62% of cells)
    chMask = smoothstep(0.32, 0.42, rnd.x + wf.z * 0.15);
  } else if (channelId == 1) {
    // Teal: primary carrier plate (~65% of cells)
    chMask = smoothstep(0.28, 0.38, rnd.y + wf.x * 0.18);
  } else {
    // Coral: high-energy accent & chroma-slip plate (~48% of cells, flares on wavefront)
    chMask = smoothstep(0.46, 0.56, rnd3 + wf.z * 0.34);
  }

  if (chMask < 0.01) return 0.0;

  // Quantized advection phase inside the cell (strictly periodic in ph)
  float advSpeed = floor(1.0 + rnd4 * 2.99); // 1, 2, or 3 cycles per loop
  float advDir = (rnd.x > 0.5) ? 1.0 : -1.0;
  float advPhase = TAU * ph * advSpeed * advDir + wf.w * 2.4;

  // Choose one of 4 distinct codec/DCT visual archetypes per macroblock
  float arch = fract(rnd3 * 3.7 + rnd.x * 0.5);
  float val = 0.0;

  if (arch < 0.36) {
    // Archetype 1: 2D DCT Basis Interference with quantized topographic steps
    float fx = floor(1.0 + rnd.x * 3.99);
    float fy = floor(1.0 + rnd.y * 2.99);
    // Shift frequency smoothly when wavefront passes
    vec2 u = localUV;
    float d = cos(PI * fx * u.x + advPhase) * cos(PI * fy * u.y - advPhase * 0.5);
    // Add a second harmonic harmonic component
    float d2 = cos(PI * (fx + 1.0) * u.x - PI * fy * u.y + advPhase * 0.5);
    float raw = mix(d, d2, 0.35 + 0.35 * wf.z);
    // Smooth 3-step quantization (crisp graphic contours, no harsh aliasing)
    float q = raw * 2.2;
    float stepped = floor(q) + smoothstep(0.35, 0.65, fract(q));
    val = smoothstep(-0.2, 1.35, stepped);
  } else if (arch < 0.64) {
    // Archetype 2: Motion-Vector Smear Louvers (sheared parallel carrier slats)
    bool vertical = (rnd4 > 0.52);
    float axis = vertical ? localUV.x : localUV.y;
    float crossAxis = vertical ? localUV.y : localUV.x;
    float freq = floor(3.0 + rnd.y * 5.0);
    // Slight step-tear midway through the block
    float tear = step(0.45 + 0.2 * sin(TAU * ph + rnd.x * TAU), crossAxis) * (0.18 + 0.32 * wf.z);
    float wave = sin(TAU * (axis * freq + tear) + advPhase);
    float duty = mix(-0.15, 0.25, rnd3);
    val = smoothstep(duty - 0.14, duty + 0.14, wave);
    // Modulate intensity along cross-axis for printmaker gradation
    val *= mix(0.62, 1.0, smoothstep(0.0, 0.85, crossAxis));
  } else if (arch < 0.84) {
    // Archetype 3: Corner-Anchored Codec Ringing / Quarter-Wave Arcs
    vec2 corner = vec2(step(0.5, rnd.x), step(0.5, rnd.y));
    float dist = length(localUV - corner);
    float rings = floor(2.0 + rnd4 * 3.99);
    float rWave = cos(TAU * dist * rings - advPhase);
    val = smoothstep(-0.1, 0.22, rWave);
    // Clean circular envelope fade near far corner
    val *= 1.0 - 0.35 * smoothstep(0.85, 1.35, dist);
  } else {
    // Archetype 4: Architectural Negative-Space Register Block (bold graphic bars / corner L-block)
    vec2 u = localUV;
    float slide = fract(u.x + ph * advDir + rnd.x);
    float bar = smoothstep(0.18, 0.22, slide) * (1.0 - smoothstep(0.46, 0.50, slide));
    float bandY = smoothstep(0.15, 0.19, u.y) * (1.0 - smoothstep(0.81, 0.85, u.y));
    float blockSolid = bar * bandY;
    // Small contrasting accent pip inside the paper margin
    float pip = smoothstep(0.72, 0.75, u.x) * (1.0 - smoothstep(0.88, 0.91, u.x))
              * smoothstep(0.12, 0.15, u.y) * (1.0 - smoothstep(0.28, 0.31, u.y));
    val = max(blockSolid * 0.88, pip);
  }

  // Subtle internal codec block-boundary ringing highlight when wavefront is active
  float edgeDist = min(min(localUV.x, 1.0 - localUV.x), min(localUV.y, 1.0 - localUV.y));
  float ringing = smoothstep(0.08, 0.03, edgeDist) * smoothstep(0.012, 0.03, edgeDist) * wf.z * 0.45;
  val = clamp(val + ringing, 0.0, 1.0);

  return val * chMask;
}

// Evaluate one Risograph spot-ink plate (with multi-scale quadtree subdivision + hairline seams)
float samplePlate(vec2 pCanvas, float ph, int channelId) {
  vec4 wf = evalWavefront(pCanvas, ph);

  // Base 16x9 square macroblock grid
  vec2 cell0 = floor(pCanvas);
  vec2 local0 = fract(pCanvas);

  // Block-quantized motion-vector smear applied to the sampling coordinate
  vec2 mv0 = blockMotionVector(cell0 + 0.5, ph, wf);
  float chLag = (channelId == 0) ? 0.0 : ((channelId == 1) ? 0.58 : 1.18);
  vec2 pShifted = pCanvas - mv0 * (0.28 * chLag * (0.35 + wf.z));

  // Re-evaluate cell in shifted plate space
  vec2 c0 = floor(pShifted);
  vec2 l0 = fract(pShifted);
  vec4 wfC = evalWavefront(c0 + 0.5, ph);

  float h0 = hash21(c0 + 4.13);
  float hSplitType = hash21(c0 + 29.7);

  // Smooth subdivision levels driven by cell hash + traveling wavefront energy:
  // Level 0: 1x1 macroblock (240px)
  // Level 1: 2x1, 1x2, or 2x2 coding unit (120px)
  // Level 2: 4x4 fine sub-block (60px) inside the peak wavefront crest
  float split1Weight = smoothstep(0.32, 0.52, h0 * 0.65 + wfC.z * 0.65);
  float split2Weight = smoothstep(0.66, 0.86, h0 * 0.45 + wfC.z * 0.85);

  // Compute Level 0 pattern & hairline gutter
  float gutter0 = 0.022;
  float mask0 = smoothstep(gutter0 * 0.5, gutter0 * 1.15, l0.x)
              * smoothstep(gutter0 * 0.5, gutter0 * 1.15, 1.0 - l0.x)
              * smoothstep(gutter0 * 0.5, gutter0 * 1.15, l0.y)
              * smoothstep(gutter0 * 0.5, gutter0 * 1.15, 1.0 - l0.y);
  float ink0 = evalCellPattern(l0, c0, 0.0, ph, wfC, channelId) * mask0;

  // Compute Level 1 (asymmetric HEVC-style 2x1, 1x2, or 2x2 subdivision)
  vec2 subDiv1 = (hSplitType < 0.30) ? vec2(2.0, 1.0)
               : ((hSplitType < 0.60) ? vec2(1.0, 2.0) : vec2(2.0, 2.0));
  vec2 p1 = l0 * subDiv1;
  vec2 c1 = c0 * subDiv1 + floor(p1);
  vec2 l1 = fract(p1);
  vec2 g1 = vec2(0.024) * subDiv1;
  float mask1 = smoothstep(g1.x * 0.5, g1.x * 1.15, l1.x)
              * smoothstep(g1.x * 0.5, g1.x * 1.15, 1.0 - l1.x)
              * smoothstep(g1.y * 0.5, g1.y * 1.15, l1.y)
              * smoothstep(g1.y * 0.5, g1.y * 1.15, 1.0 - l1.y);
  float ink1 = evalCellPattern(l1, c1, 1.0, ph, wfC, channelId) * mask1;

  // Compute Level 2 (4x4 fine glitch sub-blocks at wavefront crest)
  vec2 p2 = l0 * 4.0;
  vec2 c2 = c0 * 4.0 + floor(p2);
  vec2 l2 = fract(p2);
  float g2 = 0.055;
  float mask2 = smoothstep(g2 * 0.5, g2 * 1.2, l2.x)
              * smoothstep(g2 * 0.5, g2 * 1.2, 1.0 - l2.x)
              * smoothstep(g2 * 0.5, g2 * 1.2, l2.y)
              * smoothstep(g2 * 0.5, g2 * 1.2, 1.0 - l2.y);
  float ink2 = evalCellPattern(l2, c2, 2.0, ph, wfC, channelId) * mask2;

  float ink = mix(ink0, ink1, split1Weight);
  ink = mix(ink, ink2, split2Weight);

  // Subtle horizontal-sync micro-slip bar along active wavefront edges
  float hSlice = floor(pShifted.y * 16.0);
  float sliceRnd = hash21(vec2(hSlice, floor(c0.x) + 51.2));
  float microSlip = smoothstep(0.76, 0.94, sliceRnd) * wf.x * 0.42;
  if (channelId == 2 && microSlip > 0.05) {
    float barMask = smoothstep(0.05, 0.15, fract(pShifted.y * 16.0))
                  * (1.0 - smoothstep(0.85, 0.95, fract(pShifted.y * 16.0)));
    ink = max(ink, microSlip * barMask * mask0);
  }

  return clamp(ink, 0.0, 1.0);
}

void main() {
  // Exact 16x9 square coordinate space across the full 3840x2160 canvas
  vec2 uv01 = gl_FragCoord.xy / resolution.xy;
  vec2 p = vec2(uv01.x * 16.0, uv01.y * 9.0);

  // Subtle Risograph press-sheet physical registration offsets (in macroblock units)
  vec4 wfHere = evalWavefront(p, phase);
  float ca = cos(waveAngle);
  float sa = sin(waveAngle);
  vec2 waveDir = vec2(ca, sa);

  // Dynamic plate slip splits the 3 spot-ink drums apart as the wavefront sweeps past
  vec2 slipT = baseMisregT + waveDir * (0.045 + 0.11 * wfHere.z);
  vec2 slipC = baseMisregC - waveDir * (0.055 + 0.14 * wfHere.z) + vec2(-sa, ca) * 0.035 * wfHere.w;

  // Temporal 4:2:0 chroma lag (strictly periodic in [0, 1))
  float phI = phase;
  float phT = fract(phase - 0.016);
  float phC = fract(phase - 0.032);

  float inkI = samplePlate(p, phI, 0);
  float inkT = samplePlate(p + slipT, phT, 1);
  float inkC = samplePlate(p + slipC, phC, 2);

  // Tactile Risograph newsprint paper fiber + soy-ink drum stipple (organic, grid-free)
  vec2 paperCoord = gl_FragCoord.xy * 0.018;
  float paperBroad = snoise(vec3(paperCoord * 0.18 + seed, 1.3));
  float paperFiber = snoise(vec3(paperCoord * vec2(1.4, 3.8) + seed * 2.1, 4.7)) * 0.55
                   + snoise(vec3(paperCoord * vec2(3.6, 1.2) + seed * 3.7, 8.2)) * 0.45;
  float fineGrain = hash21(gl_FragCoord.xy + vec2(13.7, 29.3)) - 0.5;

  // Soy-ink drum stipple: mid-tone ink densities pick up authentic Risograph tooth
  float stippleI = 1.0 + (paperFiber * 0.12 + fineGrain * 0.14) * (1.0 - inkI * 0.45);
  float stippleT = 1.0 + (paperFiber * 0.13 - fineGrain * 0.14) * (1.0 - inkT * 0.45);
  float stippleC = 1.0 + (paperFiber * 0.12 + fineGrain * 0.15) * (1.0 - inkC * 0.45);

  inkI = clamp(inkI * stippleI * 0.90, 0.0, 0.94);
  inkT = clamp(inkT * stippleT * 0.88, 0.0, 0.92);
  inkC = clamp(inkC * stippleC * 0.90, 0.0, 0.94);

  // Warm Oatmeal Newsprint Paper Ground (#ece7dc)
  vec3 paper = vec3(0.925, 0.906, 0.863);
  paper += vec3(0.014, 0.012, 0.009) * paperBroad;
  paper += vec3(0.018, 0.016, 0.013) * paperFiber;
  paper += vec3(0.012) * fineGrain;

  // Subtractive Risograph Spot-Ink Filters (multiply over paper for true overprint mixing)
  // Peacock Teal (#0f8b8d), Fluorescent Coral (#f1503c), Deep Federal Indigo (#1c2356)
  vec3 inkTeal   = vec3(0.075, 0.585, 0.595);
  vec3 inkCoral  = vec3(0.985, 0.340, 0.255);
  vec3 inkIndigo = vec3(0.145, 0.175, 0.415);

  // Layer order: Teal first, then Fluorescent Coral, then Federal Indigo key plate
  vec3 col = paper;
  col = mix(col, col * inkTeal,   inkT);
  col = mix(col, col * inkCoral,  inkC);
  col = mix(col, col * inkIndigo, inkI);

  // Subtle translucent ink sheen where Coral + Indigo or Teal + Coral double-overprint
  float overprint = inkT * inkC + inkC * inkI * 0.85;
  col = mix(col, col * vec3(0.92, 0.88, 0.95), clamp(overprint * 0.35, 0.0, 0.35));

  // Very gentle paper-edge warmth (no heavy dark vignette; preserve full-bleed bright paper polarity)
  vec2 cDist = (uv01 - 0.5) * vec2(1.0, 0.85);
  float edgeWarm = smoothstep(0.35, 0.82, length(cDist));
  col = mix(col, col * vec3(0.975, 0.968, 0.952), edgeWarm * 0.45);

  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
