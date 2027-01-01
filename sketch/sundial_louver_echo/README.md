# sundial_louver_echo

## Metadata
- **Date**: 2027-01-01
- **Genre**: Architectural / Brutalism / Geometric
- **Composition Archetype**: Full-Bleed Continuous Field
- **Motion Archetype**: Poly-Rhythmic Phase Interference
- **Tonal Family**: Rich Saturated Color Field
- **Theme**: A sunlit cadmium-gold architectural wall crossed by three invisible rotating louver screens whose overlapping penumbras beat in poly-rhythmic shadow interference, opening and closing crisp parallelograms of chromatic sunlight.
- **Technique**: Analytic 3-screen optical louver shadow-casting with depth-differentiated solar penumbra softness, grazing chromatic dispersion, and lime-plaster trowel micro-relief in GLSL (`sundial_louver_echo.glsl`).
- **Logic Lab Reference**: None

## Concept
An `EXPERIMENT` slot exploring pure minimalist architectural shadow-casting with zero particles or organic curves. Three oblique louver planes at distinct distances from a warm cadmium-ochre stucco wall (`#d69e28`) drift and rock in serene poly-rhythmic ratios across a seamless 17-second loop. Their overlapping shadows build a four-tier physical tonal hierarchy — white-gold direct sunlight (`#fff6d8`) with hairline cyan/tangerine optical dispersion edges, roasted umber (`#8c5518`), deep mahogany-plum (`#3f1c24`), and velvet indigo-black (`#121322`).

## Technical Details
- **Renderer**: P2D (OpenGL GLSL fragment shader, no PostFX)
- **Simulation**: Analytic perspective-sheared 3-screen louver transmission with finite-sun penumbra gradients and RGB grazing chromatic offset in GLSL
- **Visuals**: Tactile trowel-plaster micro-relief, soft-penumbra optical shadow hierarchy, and seamless poly-rhythmic aperture breathing
- **Animation**: 17s (1020 frames @ 60fps, seamless loop)
