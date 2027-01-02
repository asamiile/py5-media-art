#ifdef GL_ES
precision highp float;
#endif

uniform vec2 resolution;
uniform float time;
uniform float progress;   // 0.0 .. 1.0 across 20s multi-act evolution
uniform float seed;       // random per run
uniform float strataTilt; // slight diagonal sweep angle per run

#include "noise.glsl"

const float PI = 3.14159265359;
const float TAU = 6.28318530718;

// Smooth act envelope helpers
float actCurve(float t, float a, float b, float c, float d) {
  return smoothstep(a, b, t) * (1.0 - smoothstep(c, d, t));
}

// Compute the 4-act magnetic field strength, labyrinth coupling, and lateral ripple energy
// Returns: x = spikeHeight, y = labyrinthMix, z = capillaryEnergy, w = baseSwell
vec4 evalActs(float t) {
  // Act I (0.00..0.24): Calm oiled swells with rising magnetic potential
  // Act II (0.20..0.58): Rosensweig peak eruption along oblique strata
  // Act III (0.45..0.82): Labyrinthine ridge braiding & transverse capillary drift
  // Act IV (0.76..1.00): Viscous hysteresis & quiet resolution
  float spikeHeight = 0.22 + 0.78 * actCurve(t, 0.08, 0.36, 0.72, 0.96);
  float labyrinthMix = actCurve(t, 0.34, 0.56, 0.76, 0.95);
  float capillaryEnergy = 0.18 + 0.82 * actCurve(t, 0.22, 0.50, 0.78, 0.97);
  float baseSwell = 0.55 + 0.45 * sin(t * PI);
  return vec4(spikeHeight, labyrinthMix, capillaryEnergy, baseSwell);
}

// Stratified Rosensweig ferrofluid heightfield h(xz)
float ferroHeight(vec2 p, float t, vec4 acts) {
  // Tilt world space slightly for diagonal sweep across the horizon
  float ct = cos(strataTilt);
  float st = sin(strataTilt);
  vec2 q = vec2(p.x * ct - p.y * st, p.x * st + p.y * ct);

  // Slow viscous advection along the strata
  float driftX = t * 2.4;
  float driftZ = t * 1.1;

  // 1. Primary stratified magnetic horizon bands (full-width ridges)
  float warp = snoise(vec3(q * 0.28 + seed * 0.17, t * 0.55)) * 0.95
             + snoise(vec3(q * 0.62 - seed * 0.11, t * 0.85)) * 0.38;
  float strataPhase = q.y * 2.35 + warp * (0.85 + 0.65 * acts.y) - driftZ;
  float strataWave = 0.5 + 0.5 * cos(strataPhase);

  // 2. Hexagonal Rosensweig instability lattice (3 wavevectors at 60 deg)
  vec2 k1 = vec2(1.0, 0.0);
  vec2 k2 = vec2(0.5, 0.8660254);
  vec2 k3 = vec2(-0.5, 0.8660254);

  vec2 hp = q * 2.55 + vec2(-driftX * 0.55, driftZ * 0.40) + warp * 0.42;
  float hex = (cos(dot(hp, k1)) + cos(dot(hp, k2)) + cos(dot(hp, k3))) / 3.0;
  // Smooth conical ferrofluid peaks (C2-continuous, bounded gradient)
  float spikes = pow(max(0.0, hex * 0.52 + 0.48), 2.4);

  // 3. Smooth C2 braided labyrinthine ridge field (Act III magnetic domain walls)
  vec2 lp = q * 0.68 + vec2(driftX * 0.30, -driftZ * 0.38);
  float n1 = snoise(vec3(lp + seed * 0.31, t * 0.45));
  float n2 = snoise(vec3(lp * 1.35 + vec2(n1 * 0.75, -n1 * 0.65) - seed * 0.23, t * 0.55));
  float labyWave = 0.5 + 0.5 * cos(q.y * 1.75 + n2 * 1.85 - driftZ * 0.85);
  float laby = pow(clamp(labyWave, 0.0, 1.0), 1.85);

  // 4. Gentle, low-aliasing capillary ripples riding on the wet liquid meniscus
  float cap = sin(q.y * 4.6 + q.x * 1.9 - t * 6.5 + n1 * 1.8) * 0.014 * acts.z
            + snoise(vec3(q * 2.4 + vec2(-driftX * 0.6, driftZ * 0.6) + seed, t * 0.9)) * 0.018 * acts.z;

  // Combine: calm swells always visible from frame 1; Rosensweig cones & braided ridges rise in Acts II-III
  float swell = (strataWave * 0.38 + 0.12 * sin(q.x * 0.65 - driftX * 0.45 + warp)) * acts.w;
  float eruption = mix(spikes, spikes * 0.52 + laby * 0.68, acts.y) * (0.40 + 0.60 * strataWave) * acts.x * 0.88;

  return swell + eruption + cap;
}

// Compute surface normal via central differences
vec3 ferroNormal(vec2 p, float t, vec4 acts, float eps) {
  float hL = ferroHeight(p - vec2(eps, 0.0), t, acts);
  float hR = ferroHeight(p + vec2(eps, 0.0), t, acts);
  float hD = ferroHeight(p - vec2(0.0, eps), t, acts);
  float hU = ferroHeight(p + vec2(0.0, eps), t, acts);
  return normalize(vec3(hL - hR, 2.0 * eps, hD - hU));
}

// Raymarch heightfield y = ferroHeight(p.xz) with tight Lipschitz stepping + binary refinement
float raymarchFerro(vec3 ro, vec3 rd, float t, vec4 acts) {
  float dist = 0.25;
  float maxDist = 26.0;
  float prevDist = dist;

  for (int i = 0; i < 112; i++) {
    vec3 pos = ro + rd * dist;
    float h = ferroHeight(pos.xz, t, acts);
    float diff = pos.y - h;
    if (diff < 0.003) {
      // 3-step binary search refinement for crisp, stair-step-free silhouettes
      float lo = prevDist;
      float hi = dist;
      for (int j = 0; j < 3; j++) {
        float mid = 0.5 * (lo + hi);
        vec3 mp = ro + rd * mid;
        if (mp.y - ferroHeight(mp.xz, t, acts) < 0.0) {
          hi = mid;
        } else {
          lo = mid;
        }
      }
      return 0.5 * (lo + hi);
    }
    prevDist = dist;
    // Conservative Lipschitz step eliminates distant cone stair-stepping
    float stepSize = max(0.022, diff * 0.24 + dist * 0.0065);
    dist += stepSize;
    if (dist > maxDist) break;
  }
  return -1.0;
}

void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5 * resolution.xy) / resolution.y;
  float t = progress;
  vec4 acts = evalActs(t);

  // Camera: low, expansive grazing view over the stratified ferrofluid horizon
  // Gentle breath in elevation across the 4 acts (keeps movement serene and comfortable)
  float camY = 1.95 + 0.22 * sin(t * PI);
  float camX = sin(t * TAU * 0.5) * 0.45;
  vec3 ro = vec3(camX, camY, -3.2);

  // Look slightly down across the receding horizon with subtle roll matching strataTilt
  vec3 target = vec3(camX * 0.3, 0.32, 6.5);
  vec3 fwd = normalize(target - ro);
  vec3 right = normalize(cross(vec3(sin(strataTilt * 0.35), cos(strataTilt * 0.35), 0.0), fwd));
  vec3 up = cross(fwd, right);

  vec3 rd = normalize(fwd * 1.48 + right * uv.x + up * uv.y);

  // Nocturnal sky / atmospheric horizon gradient (#0c0f16 -> #1c2432 -> #2c3544 near horizon)
  float skyElev = clamp(rd.y * 2.4 + 0.18, 0.0, 1.0);
  vec3 skyDeep    = vec3(0.047, 0.059, 0.086); // #0c0f16 nocturnal indigo-charcoal
  vec3 skyMid     = vec3(0.115, 0.142, 0.188); // graphite mist
  vec3 skyHorizon = vec3(0.245, 0.285, 0.345); // cool pewter silver horizon haze
  vec3 skyCol = mix(skyHorizon, skyMid, smoothstep(0.0, 0.38, skyElev));
  skyCol = mix(skyCol, skyDeep, smoothstep(0.30, 1.0, skyElev));

  // Subtle horizontal atmospheric cloud-band strata in the upper sky
  float skyBand = snoise(vec3(uv.x * 1.4 + seed * 0.2, uv.y * 6.5 - t * 0.35, t * 0.4));
  skyCol += vec3(0.045, 0.052, 0.065) * smoothstep(-0.2, 0.7, skyBand) * (1.0 - skyElev);

  // Single restrained accent glow on the far oblique horizon (warm copper-amber lamp)
  vec3 accentDir = normalize(vec3(0.42 * cos(strataTilt), 0.13, 0.90));
  float accentGlow = pow(max(dot(rd, accentDir), 0.0), 18.0);
  float accentHalo = pow(max(dot(rd, accentDir), 0.0), 4.5);
  vec3 copperAccent = vec3(0.910, 0.470, 0.220); // #e87838 grazing copper-amber
  skyCol += copperAccent * (accentHalo * 0.14 + accentGlow * 0.35) * (0.45 + 0.55 * acts.x);

  vec3 col = skyCol;

  float hitDist = raymarchFerro(ro, rd, t, acts);
  if (hitDist > 0.0) {
    vec3 pos = ro + rd * hitDist;
    float h = ferroHeight(pos.xz, t, acts);
    float eps = 0.012 + hitDist * 0.0022;
    vec3 N = ferroNormal(pos.xz, t, acts, eps);
    vec3 V = -rd;
    vec3 R = reflect(rd, N);

    // Schlick Fresnel for glossy liquid magnetite (high F0 ~ 0.16 for metallic colloidal fluid)
    float NdotV = max(dot(N, V), 0.0);
    float fresnel = 0.16 + 0.84 * pow(1.0 - NdotV, 4.2);

    // Cool overhead/grazing silver studio rim light
    vec3 keyDir = normalize(vec3(-0.38, 0.48, 0.78));
    vec3 H_key = normalize(keyDir + V);
    float diffKey = max(dot(N, keyDir), 0.0);
    float specKey = pow(max(dot(N, H_key), 0.0), 56.0);
    float sheenKey = pow(max(dot(N, H_key), 0.0), 12.0);

    // Secondary grazing copper-amber horizon lamp (ONLY on steep wet ridge slopes)
    vec3 H_acc = normalize(accentDir + V);
    float specAcc = pow(max(dot(N, H_acc), 0.0), 44.0);
    float broadAcc = pow(max(dot(N, H_acc), 0.0), 10.0);
    float slopeMask = smoothstep(0.18, 0.72, 1.0 - N.y);

    // Base liquid magnetite body (oiled charcoal-indigo in troughs, pewter on crests)
    vec3 troughCol = vec3(0.055, 0.068, 0.095);
    vec3 crestCol  = vec3(0.195, 0.228, 0.280);
    float heightFactor = smoothstep(0.12, 1.25, h);
    vec3 bodyCol = mix(troughCol, crestCol, heightFactor);

    // Environment reflection approximation (cool mercury silver sky dome)
    float reflElev = clamp(R.y * 1.8 + 0.15, 0.0, 1.0);
    vec3 envRefl = mix(vec3(0.55, 0.62, 0.72), vec3(0.14, 0.17, 0.24), smoothstep(0.0, 0.75, reflElev));
    // Crisp specular horizon ribbon reflected across liquid swells
    float horizonRibbon = smoothstep(0.28, 0.0, abs(R.y - 0.06));
    envRefl += vec3(0.32, 0.36, 0.42) * horizonRibbon;

    // Combine diffuse + metallic Fresnel reflection + specular highlights
    vec3 surfCol = bodyCol * (0.45 + 0.75 * diffKey);
    surfCol = mix(surfCol, envRefl, fresnel * 0.78);
    surfCol += vec3(0.76, 0.82, 0.90) * (specKey * 1.15 + sheenKey * 0.22);

    // Single restrained accent: warm copper-amber reflection strictly on steep wet meniscus ridges
    float accStrength = (specAcc * 1.85 + broadAcc * 0.48) * slopeMask * (0.42 + 0.58 * acts.x);
    surfCol += copperAccent * accStrength;

    // Ambient occlusion in deep inter-ridge valleys
    float valleyAO = smoothstep(-0.05, 0.65, h);
    surfCol *= mix(0.58, 1.0, valleyAO);

    // Atmospheric horizon fog (blends distant ridges smoothly into misty pewter horizon)
    float fog = 1.0 - exp(-pow(hitDist * 0.058, 1.75));
    col = mix(surfCol, skyCol, clamp(fog, 0.0, 1.0));
  }

  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
