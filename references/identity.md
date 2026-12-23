# Identity

[Facts](#five-facts) · [Traits](#three-traits-with-their-limits) · [World](#choose-the-world) · [Pieces](#make-the-pieces) · [Words](#set-the-voice) · [Test](#test-it-on-three-surfaces) · [Write it down](#write-it-down)

For a product that has no brand yet. One that has a logo, a color, a typeface or a brand guide keeps all of it, and this page only fills the gaps.

An identity is a few decisions that repeat until people know the product without its name. It grows from the work the product does, not from its category.

## Five facts

Write one line for each, from the request, the app and its data. Mark a guess as a guess.

1. Who holds the phone, and what they were doing a minute ago.
2. What the product replaces: a notebook, a phone call, a queue, a wall chart.
3. What going wrong would cost them.
4. What this product does that its neighbors do not.
5. A word the people in this work use and outsiders do not.

## Three traits with their limits

Each trait comes from a fact and names the fault it must not turn into. For the piano tuner app of the [look guide](look.md):

```text
Traits: exact, not cold; patient, not slow; well worn, not old-fashioned
From: a wrong figure means a second visit; one piano takes two hours; tuners keep their tools for life
```

A trait that every product would claim, such as simple, modern, friendly or trusted, decides nothing. Replace it with one that rules something out.

## Choose the World

Find two or three candidates with [the look guide](look.md#find-the-world) and keep the one that carries all three traits. Write what it rules out in one line: "no black and white keys, no staves, no gold".

## Make the pieces

| Piece | Decide | Holds when |
| --- | --- | --- |
| Name | Set it in type before drawing any mark: the family from the look note, its weight, case and spacing, and one letter changed on purpose if that helps | It is read at 14 px and still itself in one color |
| App icon | One shape from the World or the signature, in two tones. No words, no phone, no category symbol such as a cart or a tooth | It is told apart at 48 px among eight others, and as a plain silhouette |
| Color | The one accent and its job, and the neutrals mixed from it, as [color](color.md) says | It can be said in words: "felt red for the next string, on white" |
| Type voice | One family for the first read, one for the rest or the same | A heading alone could not come from another app |
| Icons | One set, its stroke matched to the text's stems | They look drawn by the same hand as the letters |
| Shape | The corner of small, medium and large parts, and the one line or edge that repeats | A cropped corner of any screen shows it |

The app's own icon follows each platform. On Android each layer is 108 dp square, the middle 66 dp are always seen, and one more layer in a single color serves themed icons. On iOS draw a full square at 1024 px without rounded corners, and check it in dark, clear and tinted.

No name yet? Use a plain working name that says what it does and call it that. Whether a name or mark is free to use is a question for a trademark search, so say it was not checked.

## Set the voice

Write three real lines in the language of the people who use it, each beside the line any app would use:

| Place | Any app | This one |
| --- | --- | --- |
| Main action | Continue | Next string |
| Nothing here yet | No data found | No pianos yet. The first one is usually your own |
| Something failed | An error occurred | The microphone lost the note. Strike A4 again |

Say what happened and what to do, in words this work already uses. Leave jokes out where something can go wrong.

## Test it on three surfaces

Draw the app icon at 180 and 48 px, the first screen and one empty state on one page, in light and dark, and look at it twice the size:

```sh
python3 "<skill>/scripts/close_up.py" identity.png identity.html --size 390x844
```

- Cover the name. Do the three still belong to one product?
- Put another product's name on it. If it fits, go back to the facts.
- Take each trait in turn and point at what shows it. A trait with nothing to point at is still only a word.

## Write it down

The facts, the traits, the World and what it rules out open the [DESIGN.md](design-system.md#designmd). The colors, type and corners become [tokens](design-system.md#make-the-source).
