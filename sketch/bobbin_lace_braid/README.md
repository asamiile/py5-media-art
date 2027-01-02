# bobbin_lace_braid

## Metadata
- **Date**: 2027-01-01
- **Genre**: Textile / Calligraphy / Procedural Craft
- **Composition Archetype**: Full-Bleed Continuous Field
- **Motion Archetype**: Persistent Trail Accumulation & Decay
- **Tonal Family**: Mid-Tone Atmospheric Dusk / Celadon Slate
- **Theme**: Pairs of weighted silk and metallic bobbins glide across a smoked-umber linen field, twisting and crossing into an endless web of braided lace ribbons whose older passes dissolve gently into velvet shadow.
- **Technique**: Pure `P2D` vectorized NumPy persistent-trail calligraphic ribbon accumulation (`py5.QUADS` / `py5.vertices`) with coupled counter-traveling bobbin pairs, sinusoidal braid-twist offsets, depth-modulated stroke widths, and translucent ground decay.
- **Logic Lab Reference**: None

## Concept
Full-bleed woven field of 260 paired bobbin strands (520 threads) drifting across a mid-tone smoked-umber linen ground (`#3e3834`). Each pair orbits a shared serpentine streamfunction path while twisting around its partner, weaving unbleached silk chalk (`#efe9dc`), warm flax (`#cfc4b0`), misty sage-celadon (`#89a89d`), deep espresso under-shadows (`#241f1c`), burnished honey-gold (`#e8a846`), and muted rose-madder (`#d66e56`) ribbons with luminous crossing knots as older passes fade softly into the linen ground.

## Technical Details
- **Renderer**: P2D (pure CPU/NumPy batched `QUADS`, no GLSL shader)
- **Simulation**: 260 paired counter-traveling bobbin trajectories with curl-braid streamfunction modulation and toroidal wrapping
- **Visuals**: Persistent translucent ground veil (`fill(62, 56, 52, 7)`) over pre-warmed initial weave, velocity/depth-modulated ribbon widths, and diamond crossing stitch pips
- **Animation**: 18s (1080 frames @ 60fps)
