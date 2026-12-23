# Design Exploration

The deliverable is a comparison the user can see. Inspect the app read-only. Put prototypes in a separate scratch or deliverables directory outside the app. Leave source, configuration, dependencies and user data untouched while the choice is pending.

A request for three different apps is a batch of three briefs. Produce one design per app in Autopilot unless the user also requests alternatives.

## Produce a fair comparison

1. **Fix the constants.** Use the same screen, task, viewport, synthetic records and UI state for every option. Keep brand colors, the real logo when available, required fields, validation and confirmation steps.
2. **Write one [layout note](../SKILL.md#2-settle-the-structure-before-the-style) and one [look note](look.md#write-the-look-note) per concept before drawing any.** Make as many as the user named, or three, labeled A, B and C. Each must answer a different question about the task. If two Shape lines could describe the same screen, replace one. Without a brand, each concept has its own World. A new color, typeface or card style alone is not a new concept.

   Options for a design system or a UI kit share one layout, the same real screen drawn in each, and differ in their look note, because the look is what is being chosen.

   | Vary | For example |
   | --- | --- |
   | What leads | The next item, the whole set, or the exception |
   | How content occupies space | A surface, a table, a sequence, a single object |
   | Where the action happens | In place, in a dock, on a second step |
   | How much is visible | Dense overview, or one thing with depth |

3. **Render them side by side** and look at the picture. The second command blurs and grays the screens so only structure remains. If two still read the same, rework one.

   ```sh
   python3 "<skill>/scripts/preview_sizes.py" a.html compare.html --compare b.html c.html --capture compare.png --audit
   python3 "<skill>/scripts/preview_sizes.py" a.html squint.html --compare b.html c.html --squint --capture squint.png
   ```

   Run the [pressure checks](../SKILL.md#5-look-at-it-under-pressure) and the [finish pass](look.md#finish) on every option so none wins on polish alone. If no rendering or file tools exist, provide three structured wireframes in the response and disclose the limitation.
4. **Recommend one.** Give one advantage and one tradeoff per concept, judged against the same user goal. Do not claim a faster path without testing the same task. Show or link the comparison, ask which concept or combination to use, then stop. Continue only if the user already authorized choosing and implementing.
5. **Carry the choice into the real framework.** Reuse components, verify against the chosen concept and explain necessary platform adaptations.

## Two worked examples

**Reviewing a scanned document.** A, *quick review*, puts the key values above editable fields with a persistent action. Fast for routine scans, less room for the document. B, *document first*, pairs the source with a draggable details sheet. Strong for comparing, fewer fields at once. C, *exceptions first*, leads with missing or conflicting values and folds the rest. Best for corrections, but it depends on reliable flags. Use existing validation signals or label the flags as a proposed dependency.

**Choosing a class at a gym.** A, *timetable*, aligns times down one edge and shows remaining spots. Best for a fixed free hour. B, *by coach*, leads with people and their next session. Best for regulars, slower for a given time. C, *my week*, shows open gaps around what is already booked. Best for planning, weak for a first visit.

Derive directions from the product at hand. Do not reuse these layouts by habit or add invented AI confidence to a production interface.
