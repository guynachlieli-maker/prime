# Modelling the object in code

Build it in `buildProduct`. Work in units where the object has a radius of about 1 and
is centred on 0. Return `{parts, rest, dress, tick}`; the comment above the function
says what each means. Building in code avoids licences and heavy files, and gives real
separate layers. If a ready model is needed instead (sketchfab.com), check its licence
and that its parts are separate meshes, or it cannot come apart.

## Shapes that carry most objects

- **Anything round** (bottle, cup, bun, bezel): `lathe([[radius,height],...])`. The
  helper adds small chamfers, and those catch the light and make metal look real.
- **Flat cut parts** (gears, blades, brackets): `THREE.Shape` with holes, then
  `ExtrudeGeometry` with a small bevel. See `extrude` and `gearPoints` in the watch.
- **Soft or irregular** (cheese, lettuce, meat, fabric): a dense simple mesh put through
  `warp(geo, v => ...)`. Sums of two or three sines at different frequencies look
  natural; one sine looks like a flower.
- **Many small copies** (seeds, screws, stitches, windows): `scatter`, one draw call.
- **Bent straps, cables, handles**: move the vertices of a box along a Bezier curve, as
  in the watch strap.
- **Print, labels, engraving, cut surfaces**: draw them with `paint` on a canvas and use
  it as `map`. Load the font before drawing.

## Materials

- Metal: `metalness:1`, roughness .15 to .25 polished, .35 to .5 brushed.
- Wet or glazed: `MeshPhysicalMaterial` with `clearcoat` .5 to 1.
- Leather, bread, skin: roughness .5 to .8 with a noise `bumpMap`.
- Glass: a transparent standard material at opacity .1 to .2 plus a thin brighter ring at
  the edge, otherwise it vanishes. Skip `transmission`: it is slow on phones.
- Colours come out darker than their hex under this lighting, so start lighter.

## Traps already hit

- Metal looked brown until the reflection room had a large dim panel facing the front.
- Cut-off ends behind the object (strap, cable) are visible at an angle. Close the loop.
- A thin sheet over a bumpy layer gets poked through. Make the lower one about 7% narrower.
- Items with different layers need `rest` recomputed in `dress`, or gaps appear.
- An extra layer that has no label goes in `userData.with` of its neighbour so it travels
  along.
- `InstancedMesh(geometry, material, count)` is already a mesh: add it, do not wrap it in
  another `Mesh`.
- Too many small bumps read as a net pattern from a distance. Keep `bumpScale` low on metal.
- Exploded pose off screen: lower `s` in `open` inside `target()`, then shift `x`.

## Moving parts

Use `tick(seconds, dt)`. `dt` is 0 for visitors who asked for less motion, so multiply by
it and they get a still object. A detail that is true for the visitor right now is worth
the effort: the watch shows their real time (`setTime` in the watch example).
