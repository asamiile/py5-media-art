# kinetic_lorenz_attractor_fluid_3d

![Preview](kinetic_lorenz_attractor_fluid_3d.png)

## Metadata
- **Date**: 2026-07-24
- **Theme**: Hundreds of thousands of points flow through the wings of the Lorenz attractor like a glowing fluid, from deep blue through white to red.
- **Technique**: Strange attractor, particle system

## Concept
The Lorenz attractor drawn as a fluid instead of a line. Its main parameter rises and falls, so the two wings slowly breathe.

## Technical Details
- **Renderer**: Java2D, pixels written with NumPy
- **Simulation**: 600,000 particles following the Lorenz equations, with a little noise to give the wings volume
- **Visuals**: Additive points colored by height, dimmer with depth, on a turning camera
- **Animation**: 15 s at 60 fps, 3840×2160
