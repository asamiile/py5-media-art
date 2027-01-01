# plaster_courtyard_sun

![Preview](plaster_courtyard_sun.png)

## Metadata
- **Date**: 2027-01-01
- **Genre**: Architectural / Brutalism / Geometric
- **Composition Archetype**: 3D Sculptural / Volumetric Space (P3D)
- **Motion Archetype**: Spatial Camera / Depth Traversal
- **Tonal Family**: High-Key Mineral & Washi (Full-Canvas Light)
- **Theme**: Sunlight slowly turns through the painted courtyards of an endless plaster city, as the viewer drifts above its stairs, walls and still pools.
- **Technique**: Periodic height-map city from recursive subdivision, ray-traced per pixel in GLSL with soft sun shadows and one-bounce sky light
- **Logic Lab Reference**: three_dimensional/heightfield_ray_casting (added from this work)

## Concept
A city of white plaster hides its color inside: terracotta, ochre and sage appear only when the view and the light reach into the courtyards. Stairs and fins rise and sink as if breathing, and shadows swing around them while the camera crosses the city once and returns to where it began.

## Technical Details
- **Renderer**: P3D, full-screen fragment shader
- **Simulation**: Exact grid traversal (DDA) of a 192 × 192-cell city that repeats seamlessly; a new city is built on every run
- **Visuals**: Soft sun, sky light with color bouncing between painted walls, reflecting pools, and plaster grain fixed to the surfaces
- **Animation**: 26s (1560 frames @ 60fps), seamless loop
