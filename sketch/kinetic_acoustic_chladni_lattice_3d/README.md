# kinetic_acoustic_chladni_lattice_3d

![Preview](kinetic_acoustic_chladni_lattice_3d.png)

## Metadata
- **Date**: 2026-07-24
- **Theme**: Golden dust settles into the still places of a standing sound wave, building a lattice that slowly turns and keeps changing shape.
- **Technique**: 3D Chladni figures, particle system

## Concept
A Chladni figure in three dimensions. Sand on a vibrating plate gathers where the plate does not move; here 600,000 particles in a box do the same while the frequencies of the wave drift.

## Technical Details
- **Renderer**: Java2D, pixels written with NumPy
- **Simulation**: 600,000 particles pushed toward the nodes of three interfering standing waves, with friction and noise
- **Visuals**: Additive bronze, gold and platinum points, dimmer with depth
- **Animation**: 15 s at 60 fps, 3840×2160
