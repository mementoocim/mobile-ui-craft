# Choosing a typeface

[Decide first](#decide-whether-to-add-one) · [Candidates](#candidates-by-voice) · [Check](#check-the-file-you-will-ship) · [Load](#load-it-in-the-app)

## Decide whether to add one

Keep the app's own typeface when it has one. Otherwise start with the system font, which is the right answer for settings, forms, utilities and most dense lists. A new typeface does not rescue a generic layout, so settle the structure first.

Add one when the product has a voice the system font cannot carry, and you can say where in the subject it comes from. Then:

- Add **one** family. Use it for the title, the key number or the reading text. Leave rows, controls and small labels in the system font unless the family is made for text.
- Use two or three weights that exist as files. A weight that is not bundled gets faked.
- Products from one company share one typeface. Do not give each app its own.
- In Design Exploration, a different font is not a different concept.

## Candidates by voice

Start from the voice, then look at two or three with the screen's real words and amounts. The list is a starting point, not a menu to rotate through. A typeface outside it is fine after the same check.

| Voice | Families | Suits |
| --- | --- | --- |
| Plain, slightly warmer than the system | Hanken Grotesk, Work Sans | Text and headings in everyday tools |
| Engineered, exact | IBM Plex Sans | Technical records, operations, labeled data |
| Editorial sans with quirks | Bricolage Grotesque, Familjen Grotesk | Short headings for culture, food, local business |
| Printed notice, poster | Special Gothic, Archivo | Heavy headings and large figures, wide or narrow |
| Road sign | Overpass | Transport, directions, distances |
| Scoreboard, instrument | Saira | Sports, timers, live values |
| Tight columns | Roboto Condensed | Tables and long names on narrow screens |
| Rounded, friendly | Nunito, Baloo 2 | Children, care, casual products |
| Learning to read | Andika | Literacy and language lessons |
| Book page | Literata, Source Serif 4 | Long reading, notes, study |
| Newspaper | Newsreader | Headlines and articles |
| Codes and references | IBM Plex Mono, Chivo Mono | Serial numbers, receipts, short codes. Not body text |

All of these come from Google Fonts under the SIL Open Font License, which allows bundling in a commercial app. Keep the license text with the app. On December 22, 2026 each file had `₱ € £ ¥ − ñ` and digits of equal width in regular and bold. Hanken Grotesk lacked `₹ ₩ ₦`. Only Baloo 2 covers Devanagari. Check any other script yourself.

**Common choices that had no `₱` that day:** Albert Sans, Atkinson Hyperlegible Next, Barlow, DM Sans, DM Serif Display, Figtree, Fredoka, Instrument Sans, Instrument Serif, JetBrains Mono, Karla, Lora, Onest, Outfit, Playfair Display, Public Sans, Red Hat Display, Roboto Slab, Rubik, Schibsted Grotesk and Sora. The phone borrows the sign from another font, so it looks wrong beside the number. Several lack `₹`, `₫`, `₩` or `₦` too.

**When the app's own typeface lacks the sign,** keep that typeface for words and set each whole amount, sign and digits together, in the system font. Tell the user. Do not swap the brand typeface or change the currency format on your own.

## Check the file you will ship

A family name proves nothing about the file you bundle. Versions and subsets differ.

1. **Characters.** Set the fallback to `monospace` in a mockup and show the real currency sign, a negative amount, accented names and any other script. A borrowed character stands out at once. So does a font that never loaded. The preview audit does not detect either.
2. **Subsets.** On the web, Google Fonts serves `₱`, `₹` and most currency signs other than `€ £ ¥` in its **latin-ext** files. A download of only the latin files loses them, even when the family has them.
3. **Digits.** Right-align 1,111.11 above 8,888.88 with tabular figures on. The edges must match. Some families claim tabular figures and still fail, or default to old-style digits that dip below the line.
4. **Look-alikes.** Compare `Il1`, `O0` and `rn m` when people read codes, names or doses.
5. **Size.** Look at the smallest label and at larger system text. A narrow or heavy face that works as a title often fails there.
6. **License.** Read the one that comes with the file. Commercial fonts often sell app use separately from desktop and web use.

## Load it in the app

Adding font files or a font package changes the project. Skip it when the user ruled out new dependencies, and use the system font.

| Framework | Scale with system text | Equal-width digits |
| --- | --- | --- |
| SwiftUI | `Font.custom(name, size: 17, relativeTo: .body)` | `.monospacedDigit()` |
| UIKit | `UIFontMetrics(forTextStyle:)` | The font descriptor's number spacing feature |
| Compose | `sp` sizes with a `FontFamily` that lists each weight | `fontFeatureSettings = "tnum"` |
| React Native, Expo | On by default. Leave `allowFontScaling` on | `fontVariant: ['tabular-nums']` |
| Flutter | On by default through `MediaQuery` | `FontFeature.tabularFigures()` |
| HTML mockup | `rem` sizes | `font-variant-numeric: tabular-nums` |

- Static packages usually carry one width. Archivo and Saira need their variable file or a separate narrow family for other widths.
- In a shareable mockup embed the font as a `data:` URL so it works offline. A linked font is fine for a quick look.
- If the font cannot be loaded or checked, use the system font and say so.
