# Work screens

[What makes one good](#what-makes-one-good) · [What stays in view](#promise-what-stays-in-view) · [Parts](#make-the-parts-work)

For tools people work in for hours: stock, invoices, orders, payroll, a till, a ward round. Someone who knows them well looks at them fifty times a day, so they may hold much more than other screens. For that they need the stronger composition, not the weaker one, and [craft](craft.md) holds here too.

## What makes one good

- **Open with the answer.** What needs someone today, short, late, wrong or waiting, said as large as a headline. Its records come next, what is there told apart from what is missing, each with the reason and what is already on the way. Behind a filter nobody finds them. All the rest follows in the order people look things up.
- **One table carries the screen.** Names on one edge, amounts on another, decimals under each other, the same parts in every row from the first to the last. The eye runs down a column and stops where something differs. Every tag, tab, band, line and button cuts into that, so choose the one that helps the most and let the others go.
- **Full, not cramped.** Small gaps inside a row, clear ones between groups, few sizes. A table set with care is beautiful. The same table in boxes is a form.
- **What this trade already reads fast is the identity**, in color too: rack codes, the colors of the aisles, the order of the shelves, a delivery note. Use one, make it large, and carry it from the list into the record. One color for trouble stands apart from it. A picture is there to tell two things apart, small and on the row.
- **The acts of the trade stand on the record.** Goods come in, go out and get counted. An invoice is sent, chased and paid. All of them have a place there, whatever today's case is: the likeliest one is filled, the others are quiet. A list needs one way in, such as a scan or a plus.

## Promise what stays in view

Most work screens need no note. A dose, an alarm or a payment that nobody can undo does, because there one figure out of sight does harm. Write down what that moment cannot do without, in the screen's own words, and nothing more: all that is promised shrinks the rest. In a mockup the note stands right after the doctype. In an existing app put its lines in your reply, not in the source.

```html
<!doctype html>
<!-- Layout note
Moment: who is holding the phone, what just happened, what they need next
Together: in view at once on every phone, in the screen's own words
  Facts: "…" the answer, and the figures it is worked out from
  Next step: "…" the main button, or each answer to the open question
  May come first: "…" what else this person can do before it
  Waiting: "…" each case still open, its figures and its action or answers
  Way out: "…" call, with name and role, change or undo
Shape: the arrangement chosen, the structurally different one rejected, and why
Pressure: what shrinks, wraps or moves below first. Nothing from Together moves, and nothing is dropped
-->
```

A line with nothing to say gets "none". On HTML `first_screen.py` ends with an error while a quoted word is out of view, missing or too small on a small phone or with larger text, and lists what else is lost or out of line. Change the screen, not the note. Only the wording of a quotation may follow the screen. In an app find each quoted word in every picture yourself.

```sh
python3 "<skill>/scripts/first_screen.py" home.html
```

## Make the parts work

| Part | What a finished one has |
| --- | --- |
| Row | What sets this record apart, such as a note, a gap or a warning, stands in words on the row. The arrow, plus or box at its end stands on one vertical line at the edge, however long the words are. An arrow opens, a plus adds |
| Field in use | Its name above it, a box or a line as wide as the answer, the caret, and the figure large. The number it is held against stands beside it in full ink |
| Number to change | In a box, on every row that has one, all boxes equally wide. A tap opens minus, plus or the keypad on that row. A number without a box only reports |
| One entry after another | The keypad or camera stays open after each save, and the next item stands in the place of the last. The one just saved shrinks to a line with its figure and an undo |
| Value already filled in | Plain text on a row with an arrow. A tap turns it into a field |
| Result | A difference, a total or a status stands with the numbers it comes from: "120 km left, 9 of 40 L" |
| Total | One line, at the top or beside the button that acts on it. It says "so far" while a case is open |
| One open question | Its answers are the buttons on the shelf, in the place of the main step, each with what it changes: "Repair now, €180", "Wait until spring, €0". The line above them says what follows the tap, such as saving. On a screen made for the question, the top has it as the largest text, such as "Repair it or wait?", then one line on why it is open, then the one thing that settles it. In a list, the entry, its amount and the question stand on the shelf above the answers |
| Several open questions | A heading counts them. Each stands open under its own facts with all its answers, and each answer says in full what it does and what that changes. No row, arrow or button leads there first. With more than three, the page scrolls through them in this same form, the one that cannot wait first, and the layout note quotes their count and the first two |
| Choice | One of several has a radio mark, any of several a check box, and each says its effect in the usual size. A plain button acts at once. Of the answers to a question the likeliest is filled, and everything beside it is outlined. Nothing that costs money is chosen beforehand |
| Main step that cannot be done yet | The step that unlocks it takes its place, by name. With several questions open above, it stays, quiet, and says what is missing |
| Photo or scan to check against | Only the part in question, from edge to edge, in whole lines with their printed names. What is in doubt stands at twice the size of the text beside it, on a small phone and with larger text too, in an open frame, and the same frame marks it in each reading. Nothing else lies on it. A button below opens the whole |
| Bar or chart | Every part has its name and value on it or beside it. In a long series, such as thirty days, those are the first, the last, the highest and the one in question. The series stays one picture in the first view, and a tap names any other part. Without them the figures do the job alone |
| Person to call | A button with a phone sign, the name and the role: "Call Amina, night vet". Outlined while another step comes first |
| Page | Opens at its top. To show the newest line, only the list scrolls |
