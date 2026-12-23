# The look

[Look note](#write-the-look-note) · [World](#find-the-world) · [Strip](#try-two-looks-on-a-strip) · [Tone](#tone-and-light) · [Type](#first-read-and-type) · [Color](#color) · [Actions](#shape-and-action) · [Signature](#signature) · [Pictures](#pictures-and-icons) · [Finish](#finish)

## Write the look note

Write it before the markup. In a mockup it is a comment right below the layout note. In an app, put it in the reply, or take it from the app's design document. An app with its own type, colors and corners keeps them: choose only Masses, First read and Signature.

```html
<!-- Look note
World: the real thing or place it comes from, the two or three qualities taken from it, and the obvious idea passed over
Masses: the 60, the 30 and the 10, each with its color, its share of the first screen and what sits on it
First read: what the eye lands on, its size and how many times the usual text that is, then what comes second
Type: how letters are made in the World, the family drawn that way and the one it beat, then each size with its job
Color: the accent with its source and its one job, the neutrals mixed from its hue, how dark differs
Shape and depth: where the light comes from, the corner of the button, the field and the card in px, each with the edge in the World it copies, what is raised and what is sunk
Signature: the part made for this product, the data that drives it and what it makes faster
-->
```

One or two sentences a line. A line is finished when it would be wrong for any other app.

## Find the world

1. List five things this person touches or looks at in that moment: a tool, a surface, something printed, a sign, the light.
2. Cross out the one a stranger would name first. Every app in the field has it.
3. Take two or three qualities from one of the rest: its lines, how its edges are made, how letters are made on it, the vivid color everyone there knows.

Qualities go into line, shape, type and the accent. A line, a stitch or a hole taken from it stands in one place, where it does a job. On every row it squeezes the words. The ground stays white, near white or near black, and layout, navigation and controls stay familiar.

The job screen of an app for piano tuners:

```text
World: the open top of an upright: a bronze iron plate, red felt woven through the strings, nickel pins in rows. Passed over: black and white keys
Masses: white ground 60%, light gray 26% under the strings already done, felt red 8% on the string in hand and "Next string"
First read: "−14" cents at 88 px, 5.2 times the text, then the note, A4
Type: letters there are cast in the iron. Besley, a heavy slab, beat Saira, which read as a car dashboard. 88 the figure, 22 the note, 17 rows, 14 support
Color: fresh felt red is the only color, on the string in hand and the step after it. Grays and ink share its hue so faintly that they read as gray and black. Sharp and flat are words. At night the ground is near black and the red one step lighter
Shape and depth: work lamp from above. The button is round like the pins, fields and panels have 3 px like the cast rim. The string in hand is raised, tuned ones lie flat
Signature: all 88 notes as one curve of cents above and below true, solid up to the string in hand. It shows where the piano drifts, and a tap goes there
```

## Try two looks on a strip

A product without a look of its own gets one by comparison. Set four parts twice, in two small files: the first read, one row, the main action and a piece of the signature, with real words and amounts. The second look starts from another thing on the list and another family.

Capture both at twice the size. Keep the one that someone in the trade would know with the words covered and that reads faster.

## Tone and light

Blurred, a finished screen still shows two or three areas that differ in tone and size.

- **Plan three.** The ground, a second area and one strong spot, about 60, 30 and 10 percent.
- **The strongest tone goes on what matters now**: the current item, the exception or the next step. What is done or normal steps back toward the ground.
- **One light, from above.** The ground, buttons, tags and cards are each one flat tone. A raised part is one step lighter than what it lies on, with two shadows in the ink's hue, `0 1px 2px` at 12 to 18 percent and `0 10px 28px` at 8 to 14. A sunk part, such as a field or a track, is one step darker with a soft inner edge at the top. In a dark theme a raised part has a 1 px white line at 8 to 12 percent inside its top edge.
- Separate with space first, then tone, then a line of ink at 10 to 14 percent. A box is for something that moves, opens or belongs together.

## First read and type

- The first read answers the question inside the user's request. A potter waiting for a kiln asks when it can be opened, not how hot it is. Set it at 2.5 to 5 times the usual text. Everything else shares two or three sizes and two weights.
- Neighbor levels differ in at least two of size, weight, tone and space.
- Usual text is 16 or 17, supporting text one size from 13 to 15. Large sizes take a line height of 1 to 1.1 and tracking of −1 to −3 percent.
- Quiet its neighbors by size, weight and space, and keep their ink full. What can be tapped also has an edge, a surface, an underline or an arrow. What is unavailable keeps its shape and words at 4.5 to 1, and says why.
- Set the currency sign and cents at 55 to 65 percent of the figure, in one text run with nothing between them. Use tabular digits and the real minus sign. Units and dates take the supporting size on the figure's baseline.
- **Big parts give way first.** Cap the first read and the signature by width and by height, such as `clamp(2.5rem, min(18vw, 10vh), 88px)`. On a small phone and with larger text the signature becomes a strip or moves below, so this moment's facts and actions stay in view. No word leaves the page.

[Choosing a typeface](fonts.md) has checked families by how their letters are made.

## Color

White, near white or near black carries the screen, and one full color says "here". [Color](color.md) is the recipe for a product with no palette or only a brand color.

- **60 percent ground**, neutral and the same on every screen. A tint, a paint tone or cream over the whole screen is a color, however pale.
- **30 percent** second surfaces and ink: grays mixed from the accent's hue.
- **10 percent accent**, vivid and with one job, the next step or the current thing. What is solid and button-sized can be tapped. Arrows, links, lines and frames are ink or gray. On a screen with one answer it may be a solid card or header, up to 25 percent.
- **Status** has its own colors, small, on the item concerned and always with a word. What is fine stays gray.
- **Dark** is mixed again from near black. The accent keeps its hue, a little lighter.

## Shape and action

- Two or three corner sizes, one per kind of part. A corner inside another is smaller by the gap.
- 4 to 8 inside a group, 12 between the parts of a row, 28 to 40 between groups, and one larger empty area on purpose. Text stands on one or two vertical lines.
- **The actions of this moment stay under the thumb**, on a shelf that says in one line what they act on and why it is its turn: "A4, 14 cents flat". The next step is its strongest part, and the way out, such as call, change or undo, stands beside it in words. Header and shelf together take at most [a third of the height](design.md#plan-how-it-yields). What scrolls slides under a firm edge, not a fade, and no line of text lies on it at the checked sizes.
- Words keep 8 px to every edge of their part, the longest one and larger text too. In a set of equal parts the longest name sets the size.

## Signature

One part shows this product's data in a form made for the job. It makes the task faster, so it gets the most care.

- Real values drive it. Check it with zero, one, thirty, a negative and a late item.
- Draw it as a plan, a section or a scale, in two or three tones of the palette under the same light. A vehicle, a tool or a person drawn for its own sake turns into clip art.
- Name every tone on the drawing itself, such as flat, true and untuned, at every size, and give the whole a text equivalent. Each part that can be tapped gets 44 pt or 48 dp however small it is drawn, or the whole is one target and says what a tap does.

## Pictures and icons

When people choose by looking, as with places, food and films, use real photographs: supplied ones first, then public domain or CC0 pictures from Wikimedia Commons or Openverse. Read the license on the picture's own page, give them one brightness and contrast, embed the file and name the source in the hand-off. A crop keeps the subject whole, head and hands too, or the picture gives way. Without one, keep a labeled place of the right size.

Icons come from one family, with strokes as heavy as the text's stems, and only where words need help.

## Finish

After the pressure renders, run the commands of [step 6](../SKILL.md#6-finish-it). In an app, enlarge a screenshot instead.

1. **Blurred.** Are there two or three areas, and is the strongest one what matters now?
2. **Counts against the note.** Compare the first read's size, the 60, 30 and 10, the corners and the families. Where they differ, change the screen or the note.
3. **Twice the size.** Write down the three places that look cheaper than a finished app, in terms someone could measure: "the 13 px label sits 3 px under the figure's baseline", "the arrow hangs 9 px below its amount". Take one of the three from what a finished app for such a job does better.
4. Fix them, capture again and go round once more. If sizes or gaps changed, repeat the pressure renders.

Look at mixed sizes on one baseline, icons centered on the letters, lines that end with what they divide, equal gaps, nested corners, and the pressed, selected and unavailable states. Then take one thing out. If task and first read survive, leave it out.
