# magnetite_ridge_swell

## Metadata
- **Date**: 2027-01-01
- **Genre**: Physical / Micro-Kinetic
- **Composition Archetype**: Stratified Horizon / Diagonal Sweep
- **Motion Archetype**: Multi-Act Temporal Evolution
- **Tonal Family**: Deep Nocturnal Monochrome + Single Accent
- **Theme**: A dark basin of liquid magnetite tilted into an endless receding horizon, where an invisible magnetic field raises oiled graphite swells into hexagonal Rosensweig peaks and braided labyrinth ridges before subsiding into stillness.
- **Technique**: Raymarched C2-continuous Rosensweig ferrofluid heightfield with 3-step binary silhouette refinement, Schlick Fresnel liquid reflections, and a single grazing copper-amber horizon lamp in GLSL (`magnetite_ridge_swell.glsl`), finished with subtle `PostFX`.
- **Logic Lab Reference**: None

## Concept
Full-bleed nocturnal horizon of colloidal liquid magnetite (`#0c0f16`–`#3b4454`) lit by a cool mercury-silver sky dome (`#b8c4d4`) and a single restrained copper-amber horizon glow (`#e87838`) that catches only on steep wet meniscus slopes. Across four distinct acts over 20 seconds, calm stratified swells nucleate into rows of smooth hexagonal Rosensweig cones, couple into braided magnetic domain-wall labyrinths with subtle capillary ripples, and relax with viscous hysteresis back into oiled stillness.

## Technical Details
- **Renderer**: P2D (OpenGL GLSL raymarched heightfield + `PostFX`)
- **Simulation**: Analytic hexagonal Rosensweig instability lattice, domain-warped C2 braided labyrinth ridges, and 4-act temporal envelope in GLSL
- **Visuals**: Schlick Fresnel colloidal-metal reflections, atmospheric horizon fog, and subtle `PostFX` bloom/tonemap/grain
- **Animation**: 20s (1200 frames @ 60fps, 4-act evolution)
