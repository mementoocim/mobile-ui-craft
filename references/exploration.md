# Design Exploration

The deliverable is a comparison the user can see. Inspect the app read-only. Put prototypes in a separate scratch or deliverables directory outside the app. Leave source, configuration, dependencies and user data untouched while the choice is pending.

## Produce a fair comparison

1. Pick the same representative screen, task, viewport, realistic synthetic content and UI state for every option. Retain recognizable brand colors and the real logo when available. Respect required fields, privacy, validation and explicit confirmation steps.
2. Default to three concepts labeled A, B and C. Change the information hierarchy, density, navigation or interaction pattern. Recoloring one layout is insufficient. Choose dimensions that fit the product.
3. Render comparable visuals. Prefer working previews or an offline, responsive HTML comparison with three phone-sized artboards, inline assets, legible labels and a stacked narrow-screen layout. SVG or individual mockups are also useful. Show or link the result. Label simulations clearly. If no rendering or file tools exist, provide three structured screen wireframes directly in the response and disclose the limitation.
4. Check each for clipping, hierarchy, reachability and fidelity to the task. State one advantage and one tradeoff per concept. Recommend one using the same user goal for all three. Ask which concept or combination to use, then stop before app changes unless the user already authorized choosing and implementing.
5. Carry the selected hierarchy and interactions into the actual framework. Reuse components, verify against the chosen concept and explain necessary platform adaptations.

## Example for invoice review

- **A · Quick review** puts supplier, date and total above editable fields and a persistent review action. Fast for routine scans, less space for the document.
- **B · Document first** pairs the source preview with a draggable details sheet. Strong visual comparison, fewer fields visible at once.
- **C · Exceptions first** leads with uncertain or missing values and groups verified fields below. Prioritizes corrections, requires reliable review flags. Use existing validation signals or label this as a proposed dependency.

For another product derive the directions from its task. Do not hard-code invoice concepts or add invented AI confidence to a production interface.
