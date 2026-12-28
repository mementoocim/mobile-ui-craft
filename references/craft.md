# Craft

These are decisions to make for this product, not a style to apply. Two products designed with this page should not look related.

## What the best shipped apps do

- **Cut words, not choices.** A shopping, travel or food screen often shows 10 to 40 words in the first view, a bank 30 to 50, and still offers several things to weigh. A picture, a figure with its unit or the edge of the next item says it sooner than a sentence. One thing is clearly largest, and it is what people came for. Everything else is a step quieter than you think it should be.
- **Make every mark plain.** A number has its unit, an unusual control its word, a color its meaning beside it. A clever idea that needs a legend is taken out.
- **Keep the bars quiet.** Navigation, back, search and filters look like the platform's own and take little attention, so the content can be loud. Pinned things hide content on every scroll: keep them low, and leave out those with nothing to do.
- **Finish the small things.** Icons and numerals centered by eye, corners that fit inside each other, text that sits on one edge, crops that keep the subject whole.

## Choose the art direction

Decide each of these on purpose, and be able to say why this product needs it:

- **What carries it.** A photograph, a face, a map, a drawn character, a material, a well-set number, a dense and beautiful table, or a sentence by someone with a voice. It should make the person feel something before they have read a word: hungry, safe, curious, proud.
- **How loud.** Quiet ground with one accent is one answer. So are a picture from edge to edge, a dark room, a field of color, several colors that each mean something, or almost no color at all. [Color](color.md) has the mixing: grays, status and dark.
- **Where the idea lives.** One idea from the product's own world, used once and well. A literal object as decoration, such as a ruler, a ticket or a gauge, must do real work or go.
- **What it never is.** Name the look everyone in this trade already has, and the look every generated page has, and leave both.

## Compose it

A screen is a page someone laid out, not a stack of parts. Decide where the eye enters and where it leaves. Set something very large against something small and a full area against an empty one. Let one part break the margin, overlap another or run off the edge if it earns it, and then plainly. Things that just touch, a crop that shaves off a corner and a button resting on words look like mistakes.

Space does the grouping: constant margins, tight inside a group, generous outside. Lines, boxes and outlines come last, when space cannot do it. Vary the rhythm, such as a tall picture, a quiet row, then a compact list. Seen blurred, two or three areas remain, and the strongest is what matters now.

## Pictures

If people choose or feel by looking, photographs lead at real size, not in strips. Describe the shoot first: light, distance, background, what is cut off. Then choose by eye from numbered sheets:

```sh
python3 "<skill>/scripts/photos.py" find shoot --unsplash ID ID ID --search "jeepney manila"
python3 "<skill>/scripts/photos.py" take shoot 3=hero 7=adobo --to img --width 1200
```

An ID is what follows `photo-` in an `images.unsplash.com` address. Those you remember are nearly always real and professional, so start with a dozen and search only for rare subjects. Take a set with one light and one distance. Where the content is yours to invent, the words follow the picture: name the dish that is on the plate. No picture twice, none wider than the tool says it stays sharp, none with another maker's name. A shoe, a phone or a car is always somebody's, logo or not: take one whose maker cannot be told or show it in use, and call it a stand-in in the hand-off. Keep the source and license it lists. No good picture? Take a direction that needs none.

Draw only what drawing does better: a map, a diagram, a simple character or object in one consistent hand. A drawing standing in for a product photograph makes a shop look fake.

## Type

Choose a voice, not a category. One family with a wide range, or two that clearly differ in job. Few sizes with real distance between them, tight leading on large lines and open on small. Usual text is 16 or 17. Figures that change or align use tabular forms. Set large type by eye: tighter letters, the currency sign and the cents smaller, the left edge corrected. [Typefaces](fonts.md) lists free ones and the signs they lack.

## Icons

One family at one weight, matched to the strokes of the text, and only where a sign is faster than its word. The platform's own for back, share, search and close.

## Depth, material and motion

Layers mean something: a sheet over the page, a bar floating above content that passes under it, a picture running beneath the text. One light, one kind of shadow, few levels. Texture only when it belongs to the product. Give the main action one good movement in which the thing touched turns into its result, fast and interruptible, and respect reduced motion. Everything else stays still.

## The platform

People on iOS and Android know where things are: bars, sheets, back, swipe, large titles, pull, haptics. Follow that for moving around, and put originality in the content. Touch targets are 44 points or 48 dp.

## Signs of a generated screen

Each appears where a decision was skipped. Go back to that decision.

Equal rounded cards under each other. Bands of flat color, one for each item. One giant number above everything. A gradient or a tint standing in for an idea. A greeting and an avatar. A label above every heading. A sentence that explains the part beside it or sells the feature. Every control outlined, a pill on every fact, three figures in three tiles, an icon in a tinted circle on every row. Emoji for icons. Colored blocks where pictures belong. A photograph blown up until it is soft. Data where every name fits on one line and every number is round. The accent, often a warm yellow, the font and the layout you made last time.
