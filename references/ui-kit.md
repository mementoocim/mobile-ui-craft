# UI kit

[Before](#before-the-first-component) · [List](#list-the-components) · [Layers](#build-in-layers) · [Contract](#write-the-contract) · [Sheet](#draw-every-state) · [Check](#check-it) · [Screen](#build-one-screen-from-it)

A kit is finished when someone can build this app's next screen from it without asking a question. It has four parts: tokens, components in the app's framework, `COMPONENTS.md` and a sheet that shows every state.

## Before the first component

- **Tokens.** Components read roles, so make or find [the source](design-system.md) first. A palette is not enough: every color needs a job in light and in dark, and `design_tokens.py check` has to pass.
- **The look.** A product with no look yet gets one first, from its busiest screen, through [the steps](../SKILL.md#3-draw-three-directions). The kit carries that look into the small parts: how a row separates, how an amount is set, what pressed feels like.
- **What exists.** In an app, list its components and the platform controls it uses. Extend those. A second button beside the old one is not a kit.

## List the components

The user's list is the scope. Without one, take three real screens of the app and write down every part that does the same job three times, then add the signature. Ten good parts beat forty from a standard list.

## Build in layers

```text
tokens → foundations → controls → product parts → patterns → screens
         text, icon    button,     record row,     review sheet,
         surface       field       amount, status  checkout bar
```

- A layer uses only the ones before it.
- A component takes data and callbacks. Fetching, saving, navigation and money sums stay in the screen.
- Variants have names for their job, such as `main`, `quiet` and `danger`. A one-off look is a new variant or stays out.
- Space around a component belongs to its parent. Height comes from the text inside.
- Wrap the platform's control where there is one, so focus, haptics and screen readers keep working.
- The component carries its own accessible name and role.

## Write the contract

`COMPONENTS.md` has one section for each component. Copy this shape and keep the words `Kind` and `States`, because the check reads them.

```markdown
# Components

## Button

Commits one step. One `main` button to a screen.

- Kind: action
- States: default, pressed, focus, disabled, loading
- Variants: main, quiet, danger
- Tokens: `accent`, `onAccent`, `line`, `radius.control`, `type.action`
- Behavior: a second tap while loading does nothing. Disabled says why, right beside it.
- Accessibility: named by its label. Loading is announced.
- Not for: moving to another screen. Use a row.

## Cents

How far a string is from true, such as −14.

- Kind: display
- States: default, true, untuned
- Variants: figure, inline
- Tokens: `ink`, `inkSoft`, `type.figure`
- Behavior: always signed, with the real minus. Zero reads "true".
- Accessibility: "14 cents flat", never "minus 14".
- Not for: other amounts.
```

The kind decides the least a component must have. Add the product's own states to it, such as `late` or `sold out`.

| Kind | For example | States at least |
| --- | --- | --- |
| `action` | Button, icon button, link | default, pressed, focus, disabled, loading |
| `control` | Checkbox, stepper, tab, a row that opens | default, pressed, focus, disabled |
| `field` | Text, amount, date, search | default, focus, filled, error, disabled |
| `display` | Amount, status, avatar, a row to read | default |
| `container` | Sheet, card, dock | default |

## Draw every state

The sheet shows each component in each of its states, in light and in dark, with real words and amounts from the product. It opens with the parts at work in one real piece of a screen, without an introduction, and follows the phone's light or dark setting. In HTML it is one page, `kit.html`, and each example carries its name, because the check reads these marks in the markup as written:

```html
<style>[data-theme] { background: var(--color-ground); color: var(--color-ink) }</style>
<section data-theme="dark">
  <button class="button main" data-part="Button" data-state="loading" aria-busy="true">Saving</button>
</section>
```

- Inside an element with `data-theme`, the exported CSS gives every role its value for that theme. The element sets its own ground and ink, as above, or its words keep the color of the page around it.
- Draw `pressed` and `focus` with a class, so they stand still in a picture.
- Name every example in plain words, and group them by component. Put the longest real name, the largest amount and an empty value on the sheet too.
- Each state differs by more than color: a word, a shape or a position. What the thing is, such as ripe, and what became of its record, such as not saved, never share one shape and tone. Unavailable keeps its shape and words at 4.5 to 1, and says why.
- In an app the sheet is a gallery screen or a set of previews in its own framework, labeled with the same names. Take pictures of it in both themes.

## Check it

```sh
python3 "<skill>/scripts/design_tokens.py" check design/tokens.json
python3 "<skill>/scripts/kit_check.py" COMPONENTS.md kit.html --tokens design/tokens.json
python3 "<skill>/scripts/style_census.py" kit.html --tokens design/tokens.json
python3 "<skill>/scripts/check.py" kit.html --dark --capture kit.png
```

The second lists every component and state that is missing from the sheet, in both themes. The third lists values that are not in the tokens, the most used first. The fourth shows the sheet on a small phone, with larger text and in dark, where cut or broken text is a fault. Go round until the first two and the last are clean, the third is [under 5 percent](design-system.md#prove-it-on-a-real-screen) and the largest amount fits. Then look at the sheet at twice the size with `close_up.py`: the same corner on the same kind of part, icons centered on the letters, one baseline in a row.

## Build one screen from it

Take the busiest screen and build it from the kit alone, then look at it as in [steps 5 and 6](../SKILL.md#5-look-compare-fix-twice). What you had to add or bend goes back into the kit. Hand over the tokens, the components, `COMPONENTS.md`, the sheet and that screen, and say which states were only drawn and which were tried.
