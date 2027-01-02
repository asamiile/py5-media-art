# bryozoan_mantle_frills

## Metadata
- **Date**: 2027-01-01
- **Genre**: Organic / Morphogenesis
- **Composition Archetype**: Asymmetric Off-Center Tension
- **Motion Archetype**: Spatial Camera / Depth Traversal
- **Tonal Family**: Rich Saturated Color Field
- **Theme**: A colony of ruffled marine bryozoan ribbons anchored off-center in deep forest-viridian water, unfurling hyperbolic biological pleats as a 3D camera orbits smoothly around their sea-glass, warm-ivory, and coral-sand edges.
- **Technique**: Vectorized 3D hyperbolic differential-growth ribbon meshes in NumPy rendered in native `P3D` via batched `py5.QUADS` / `py5.vertices` with subsurface wrap lighting, depth fog, drifting 3D spore motes, and subtle `PostFX`.
- **Logic Lab Reference**: None

## Concept
Six nested 3D hyperbolic differential-growth ribbons anchored asymmetrically off-center in an expansive, saturated deep forest-viridian (`#0a3430`) to abyssal pine-teal (`#12524a`) color field populated by drifting bioluminescent diamond spores. As a 3D perspective camera smoothly glides and orbits through the volume in a seamless 16-second loop, the multi-frequency pleated membranes breathe and unfurl in stylized sea-glass, warm alabaster, coral-ochre, and marigold-gold rim filaments.

## Technical Details
- **Renderer**: P3D (native OpenGL 3D batched `QUADS` + `PostFX`)
- **Simulation**: Parametric 3D hyperbolic differential-growth buckling harmonics and subsurface wrap shading in NumPy
- **Visuals**: 20-band stylized cel-shaded botanical relief with luminous outer edge filaments and 3D depth-parallax spore motes
- **Animation**: 16s (960 frames @ 60fps, seamless loop)
