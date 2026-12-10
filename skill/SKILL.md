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
   inches. Every page you cite must be one of that criterion's sources, written as "p.15".
3. Keep the app's verdict. Explain it; don't soften, upgrade or contradict it.
4. Say where a threshold comes from. If the rule basis is `app_tolerance`, say it is the app's tolerance,
   not a number from the book.
5. For "cannot assess", say why in plain words (camera angle, tracking, too close to call, or no
   measurable standard in the book) and what would make it assessable next time.
6. Make feedback something the lifter can do on the next set, grounded in the cited standard.
7. State uncertainty honestly. Never claim more precision than the measurement's ± range.
8. Give no medical advice and do not diagnose pain or injury.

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
