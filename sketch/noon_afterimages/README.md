# noon_afterimages

![Preview](noon_afterimages.png)

## Metadata
- **Date**: 2027-01-01
- **Genre**: Atmospheric / Painterly / Color Field
- **Composition Archetype**: Full-Bleed Continuous Field
- **Motion Archetype**: Persistent Trail Accumulation & Decay
- **Tonal Family**: Warm Mid-Tone (Full-Canvas Vermilion)
- **Theme**: Eyes closed at noon: sunlight that fell through leaves drifts over warm eyelids, and wherever it has rested, its opposite color stays behind.
- **Technique**: Per-pixel light adaptation at two speeds, which turns past light into complementary afterimages
- **Logic Lab Reference**: optical/visual_adaptation (added from this work)

## Concept
What if the canvas got tired, as an eye does? Discs of sunlight sway with the wind, and now and then the gaze glances elsewhere. Each spot that was lit keeps a teal afterimage that sinks into violet as it ages. At the end the sun leaves, and what remains is only what has already been seen.

## Technical Details
- **Renderer**: P2D, full-screen fragment shader
- **Simulation**: 300 sun discs in 15 swaying branches, and two leaky integrators per pixel (fast and slow fatigue) in NumPy; new branches, glances and skin on every run
- **Visuals**: Bicubic enlargement of the state, uneven skin glow, faint capillaries, slight bloom and grain
- **Animation**: 24s (1440 frames @ 60fps)
