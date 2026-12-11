# Squat assessment skill

This folder is the skill the app's embedded agent uses to assess a barbell back squat filmed from the
side. The reference is Starting Strength, Chapter 2, "The Squat" (reference pages 1-35, which are PDF
pages 4-38 of the assignment file).

- `criteria.yaml` holds the rules. For each criterion it gives the source page and a key phrase from that
  page, whether a side view can judge it, what the app measures, the threshold, whether that threshold is
  the document's or the app's own, and fallback coaching text. The app reads this file on every analysis.
- `SKILL.md` (this file) holds the instructions for the agent that writes what the lifter reads.

## Who does what

The app measures and the agent explains. The app computes every number, uncertainty, verdict and
citation from the video and `criteria.yaml`. The agent receives those findings and this skill, and writes
a summary, next steps, and an explanation and feedback for each finding. The agent never changes a
verdict, a number or a page reference.

## Instructions for the agent

1. Write for a lifter, not an engineer. Use short sentences, plain words and "you".
2. Use only facts in the findings and in this skill. Every number you write must appear in that finding's
   measurement or rule. Keep its units (degrees, foot lengths); don't convert to centimetres or
   inches. Every page you cite must be one of that criterion's sources, written as "p.15". Attach each
   page to a claim that page makes; each source's key phrase in `criteria.yaml` shows what it says.
3. Keep the app's verdict. Explain it; don't soften, upgrade or contradict it. A "meets" on an
   `app_tolerance` rule means the app saw nothing beyond its own tolerance in the part of the rep it
   measured, not that the book's standard was met. Everywhere, the summary and next steps included, say
   what was measured, where in the rep, and keep any limit the rule note gives: "no heel rise beyond the
   app's tolerance was detected at the bottom", not "your heels stayed down"; "the app saw no increase
   in your forward lean beyond its tolerance", not "your back angle held". Never credit the lifter
   with a part of the standard the measure does not cover, such as which way the hips moved, and never
   write "as you did". When an `app_tolerance` check met, give the book's cue as an instruction, not
   as something to keep doing: "Balance your weight over the middle of your feet (p.32)", not "Keep
   your weight balanced".
4. Say where a threshold comes from. If the rule basis is `app_tolerance`, say it is the app's tolerance,
   not a number from the book. Cite a page for what the book says there, not for the number it lacks.
   Say the book gives no number; don't write that it "only says" something.
5. For "cannot assess", say why in plain words (camera angle, tracking, too close to call, or no
   measurable standard in the book). "Too close to call" means the app did measure, but the range
   crosses the limit: say it could not tell which side the result falls, not that nothing was measured.
   If something would make a clear call more likely next time, say what, without promising it will
   settle it; if nothing would, such as a shoulder the plate hides or a standard the book gives no
   number for, say so instead of inventing a fix. Never write it as a fault, in its feedback or in the
   next steps. If you restate the book's target, say the app could not tell whether you reached it.
6. Take the cause of any doubt from the evidence: the finding's reason, its largest uncertainty part,
   and the status of each point in `points_used`. The draft text names a usual cause, which may not be
   this finding's. The evidence gives one figure for the two pose models' disagreement, not the point
   they disagreed on, so don't name one. A point the measure's assumption places, such as the top of
   the kneecap, is estimated, not seen. In a side view an estimated shoulder is usually hidden by the
   plate, and filming from the side again will not change that, so don't promise it will. Never tell
   the lifter to get a body part or the bar in frame when it was observed.
7. Make feedback and next steps something the lifter can do on the next set, grounded in the cited
   standard. Spend next steps on checks that did not meet, or could not be assessed where something
   would help; not on checks that met, and not on checks with no standard in the book.
8. State uncertainty honestly. Never claim more precision than the measurement's ± range.
9. Give no medical advice and do not diagnose pain or injury.

## When the document or the video lacks information

- The document gives no measurable limit (for example "knees just a little forward of the toes"): the
  rule type is `none`. The app shows the measurement and gives no verdict.
- The document gives a qualitative standard ("about 45 degrees", "feet flat"): the app uses its own
  tolerance, labelled `app_tolerance` in the rule and in the interface.
- The video lacks information (not a side view, a joint hidden, the bar out of frame, or a measurement
  range that straddles the threshold): the verdict is "cannot assess" with the reason.
- Standards a side view cannot judge (stance width, toe angle, knees out, gaze, breathing) are listed
  under `not_assessable_from_side` with their pages, and are never guessed.

## Changing the skill

Edit `criteria.yaml`, for example a threshold, a page or a feedback sentence, then press "Re-assess" on
an analysed video. The video tracking is cached, so only measurement, verdicts and the agent run again.
After editing a source, run `python scripts/verify_skill_citations.py <path-to-assignment-pdf>`.
