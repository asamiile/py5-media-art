// Colors of a closed eye: light (r), fresh afterimage (g) and old afterimage (b) of the state texture.
#ifdef GL_ES
precision highp float;
#endif

uniform vec2 resolution;
uniform float time;
uniform float seed;
uniform float warmth;   // how much sun reaches the eyelid
uniform vec2 stateSize;
uniform sampler2D state;

#include "noise.glsl"

// Bicubic B-spline lookup: the small state texture stays smooth at 4K.
vec3 smoothState(vec2 uv) {
  vec2 p = uv * stateSize - 0.5;
  vec2 f = fract(p);
  p -= f;
  vec2 w0 = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0;
  vec2 w1 = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0;
  vec2 w3 = f * f * f / 6.0;
  vec2 w2 = 1.0 - w0 - w1 - w3;
  vec2 g0 = w0 + w1, g1 = w2 + w3;
  vec2 a = (p - 0.5 + w1 / g0 + 0.0) / stateSize;
  vec2 b = (p + 1.5 + w3 / g1 + 0.0) / stateSize;
  return g0.y * (g0.x * texture2D(state, vec2(a.x, a.y)).rgb + g1.x * texture2D(state, vec2(b.x, a.y)).rgb)
       + g1.y * (g0.x * texture2D(state, vec2(a.x, b.y)).rgb + g1.x * texture2D(state, vec2(b.x, b.y)).rgb);
}

void main() {
  vec2 uv = gl_FragCoord.xy / resolution;
  vec2 q = (gl_FragCoord.xy - 0.5 * resolution) / resolution.y;
  vec3 s = smoothState(vec2(uv.x, 1.0 - uv.y));
  s *= s;  // stored as square roots

  // Blood-warm skin, unevenly thick.
  float thick = fbm(vec3(q * 0.9 + seed, time * 0.03), 4);
  vec3 deep = vec3(0.45, 0.085, 0.085), skin = vec3(0.80, 0.25, 0.155);
  vec3 col = mix(deep, skin, clamp(0.52 + 0.55 * thick + 0.22 * q.y, 0.0, 1.0));

  // Capillaries: thin ridges of warped noise, only readable where light passes.
  vec2 w = q * 2.6 + 0.5 * vec2(fbm(vec3(q * 2.1, seed), 3), fbm(vec3(q * 2.1 + 7.0, seed), 3));
  float r1 = 1.0 - smoothstep(0.0, 0.022, abs(snoise(vec3(w * 1.6, seed + 3.0))));
  float r2 = 1.0 - smoothstep(0.0, 0.04, abs(snoise(vec3(w * 4.3, seed + 9.0))));
  float veins = (r1 * 0.55 + r2 * 0.45) * smoothstep(0.0, 0.7, snoise(vec3(q * 1.5, seed + 20.0)));
  col *= 1.0 - veins * (0.20 + 0.16 * s.r);

  col *= mix(0.50, 1.0, warmth);

  // Tired retina: what was bright turns into its opposite, first teal, then violet.
  vec3 oldGhost = vec3(0.27, 0.095, 0.33), freshGhost = vec3(0.075, 0.43, 0.46);
  col = mix(col, oldGhost * (1.0 + 0.35 * thick), clamp(s.b * 1.9, 0.0, 0.92));
  col = mix(col, freshGhost * (1.0 + 0.35 * thick), clamp(s.g * 1.7, 0.0, 0.95));

  // The light itself: apricot, paler where discs overlap.
  vec3 sun = mix(vec3(0.97, 0.52, 0.25), vec3(1.0, 0.87, 0.66), smoothstep(0.25, 0.95, s.r));
  col = mix(col, sun * (1.0 - veins * 0.10), clamp(s.r * 1.25, 0.0, 0.96));

  gl_FragColor = vec4(col, 1.0);
}
