---
name: cinematic-site
description: "Guy's favourite website style: a cinematic, luxury, scroll-driven one-page site in a single HTML file, for ANY business or product (food, watches, cosmetics, clinics, real estate, services, apps), not just watches. A 3D object stands inside a giant thin serif headline, comes apart into layers on scroll and closes again, then parallax, glass bento cards and a magnetic buy button, in three colours. Use whenever Guy asks to build, design or upgrade a website, landing page, shop, product page or client demo site (including for his web agency), or says אתר, דף נחיתה, חנות, אתר יוקרתי, אתר תלת ממד, 'כמו אתר השעונים', 'בסגנון הזה', 'הסגנון שאהבתי', even if he does not name the style. Also use to carry the same look into posters, decks, social posts or video cards. Skip it only when he asks for a different style, or for an internal tool or dashboard."
---

# Cinematic site

Guy saw this style on a watch shop and asked for it on everything. What he loved is
the whole look, not the watch: one hero object, huge quiet type, few colours, dark
studio light, and motion tied to the scroll. Your job is to rebuild that feeling
from the new subject's own world, so two sites share a hand but never look like the
same site recoloured.

## What is here

| File | Use |
|---|---|
| `assets/template.html` | Working site (a burger restaurant). Copy it and change what the `SWAP 1` to `SWAP 7` comments mark |
| `assets/example-watch.html` | The original watch shop. Read its `buildWatch` for metal, glass, leather, gears, engraved dials and a front-to-back explosion |
| `references/subjects.md` | What the hero object, layers, palette and shapes could be for each kind of business. Read it before choosing |
| `references/modeling.md` | How to model a convincing object in code, and the traps already hit. Read it before SWAP 7 |
| `scripts/shoot.cjs` | Photographs every section on desktop and phone and tests the buttons |

## The look

These decisions make the style. Keep them unless Guy says otherwise.

- **Three colours.** A deep ground, a warm light, one accent, all taken from the
  subject. Every other tone is a `color-mix` of them. The 3D object keeps its natural
  colours. Do not reuse the burgundy or the green by default: a new subject earns a
  new palette, otherwise every client gets the same site.
- **Huge thin serif.** Noto Serif Hebrew at weight 100 to 200 for headings, 400 for
  body. The headline fills the screen edge to edge. Contrast comes from size, not
  from bold.
- **Two short words with the object in the gap.** "זמן איטי", "אש חיה". Four to seven
  letters in all works best. `fitTitle()` sizes any words and finds the gap.
- **Studio light on a dark ground.** Softboxes baked into a reflection map, plus a
  faint glow of the accent behind the object.
- **Empty space.** One idea per screen. No drop shadows, no icons, no eyebrow labels,
  no numbered sections, no gradient text.
- **One bright band.** The parallax section and footer flip to the light colour, so
  the page breathes between two dark stretches.
- **Copy is short and concrete.** Say what the thing is and does. Hebrew that sounds
  spoken, no slogans, no long dashes.

## The page, and the 12 requests behind it

Guy's original brief was twelve one-line requests. All of them belong on every site:

1. Three-colour palette. 2. Giant display headline, full width. 3. Full bleed hero.
4. 3D model with three.js instead of a photo. 5. Studio lighting on dark.
6. Smooth scroll. 7. Sticky section: the product stays, only text moves.
8. Exploded view driven by scroll. 9. Parallax, every layer at its own speed.
10. Glass cards. 11. Bento grid. 12. Magnetic buy button.

Then: thin serif, lots of space, no shadows, no coloured icons; and 60 frames per
second on a phone too.

Order: hero, exploded story (5 short steps), bright parallax band, bento of 4 items
and 3 facts, order section with a draggable live model, bright footer with the giant
brand name.

## Steps

Guy prefers a finished result over a round of questions. Choose sensible answers, say
which you chose, and build to the end in one go. Reply in Hebrew.

1. **Read the business.** If it has a site, menu or brand, use its real name, items,
   prices, contact details and colours. Never invent reviews, awards or results. If
   you made up content, say so in one small line in the footer.
2. **Choose the object** with `references/subjects.md`: something people recognise in
   half a second, with 5 to 8 real layers. A business that sells no object still has
   one (a key, a tooth, a pair of scissors).
3. **Copy the template** and go through the SWAP comments in order. Rename nothing
   else: the engine finds elements by those ids.
   - 1 palette (the CSS variables **and** `PAL`), 2 copy, 3 items and prices,
     4 `EXPLODE` axis and layers, 5 flat shapes for parallax and behind the glass,
     6 where the object stands, 7 `buildProduct`.
   - Fewer than four items: change the `grid-template-areas`, do not invent products.
   - No online sale: make the button open WhatsApp or a phone call, with the number
     also visible as text, and remove the bag.
4. **Check it:** `node scripts/shoot.cjs <page.html> <outdir>` (about 20 seconds), then
   look at `desktop.png` and `phone.png`. Look for: headline readable in full, whole
   exploded object on screen with labels clear of it, no text over the object,
   card names clear of the product, layer count in the copy matching the labels.
   Fix once or twice, then deliver. Do not loop on polish.
5. **Deliver** the way the session allows: a private artifact link and the file saved
   in the project. Offer his Cloudflare hosting for a public address. Publicly
   published pages should not say they were made with AI; he asked for that.

## Speed

The template already does this, so keep it when you change things: one canvas moved
between sections, nothing drawn while it is off screen, repeated pieces as
`InstancedMesh`, no shadow maps, pixel ratio capped at 2 (1.75 on phones) and lowered
automatically if frames drop. Aim for under 100 draw calls and 150 thousand triangles.
Never animate the shape behind the glass cards: re-blurring every frame is what makes
phones stutter. The test browser has no graphics card, so it cannot prove 60 frames per
second. Say that, and suggest opening the page on a real phone.

## The same look elsewhere

For a poster, deck, post or video card: three colours from the subject, one object under
studio light on the deep ground, one or two giant thin serif words running edge to
edge behind it, small quiet body text, one accent, and one inverted bright frame in
the set. `shoot()` in the template renders the object on a transparent background, which
gives matching product images for free. For video, load `prime-video-studio` if it is
installed; it owns the timing, and this file only supplies the look.
