# codec_slip_plates

## Metadata
- **Date**: 2027-01-01
- **Genre**: Signal / Glitch / Digital Artifacts
- **Composition Archetype**: Full-Canvas Polyptych / Rhythmic Matrix
- **Motion Archetype**: Directional Advection & Traveling Wavefronts
- **Tonal Family**: Risograph Overprint Spot Inks
- **Theme**: A three-color Risograph press sheet whose subdivided digital video macroblocks slip out of register as sweeping synchronization wavefronts shear across the paper.
- **Technique**: Multi-scale quadtree macroblock subdivision and 2D Discrete Cosine Transform (DCT) basis quantization in GLSL (`codec_slip_plates.glsl`), rendered as three temporally lagged subtractive Risograph spot-ink channels with newsprint paper fiber grain.
- **Logic Lab Reference**: Missing: quadtree_dct_chroma_lag_risograph

## Concept
Edge-to-edge rhythmic matrix of multi-scale digital video macroblocks printed across a warm oatmeal newsprint sheet (`#ece7dc`) in three translucent subtractive Risograph spot inks — Deep Federal Indigo (`#1c2356`), Peacock Teal (`#0f8b8d`), and Fluorescent Coral (`#f1503c`). Two obliquely traveling synchronization wavefronts sweep continuously across the frame, subdividing calm architectural macroblocks into rhythmic `2x1`, `1x2`, `2x2`, and `4x4` coding units while shearing the three color plates apart with 4:2:0 chroma-lag registration slip before snapping them back into rich subtractive overprints in a seamless 18-second loop.

## Technical Details
- **Renderer**: P2D (OpenGL GLSL fragment shader)
- **Simulation**: Procedural HEVC-style quadtree macroblock subdivision, 2D DCT basis interference, block-quantized motion vectors, and oblique periodic wavefront pulses in GLSL
- **Visuals**: Full-bleed 3-plate subtractive Risograph overprint color mixing with organic cellulose paper fiber and soy-ink drum stipple (no PostFX bloom)
- **Animation**: 18s (1080 frames @ 60fps, seamless loop)
