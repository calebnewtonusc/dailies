# Lessons from the attempts

Each one is a failure that happened, what caused it, and what this repo does
about it. Dates are 2026.

## 1. The AI knows the process and doesn't follow it

Concept-art sessions for a biblical film in Spider-Verse style. The AI
audited its own frames well: "character geometry is the main weakness,
isolate it, do a single grayscale sculpt." The next generation was a full
design board with every treatment again. It flagged that as a failure and
then made the same board on the next several tries.

Cause: nothing held it to its own note. Each generation was a fresh roll
with the note as one more prompt line.

The frames kept coming back with the same tells: generic heroic faces that
all looked alike, flat digital painting, low-poly-looking faces, halftone and
crosshatching over everything, heavy grain, orange-and-purple lighting,
golden halos, collage pieces with no reason to be there, poster layouts. The
AI could name most of these in its own review.

What helped: a long, technically specific shot brief (facial planes, hair
volumes, where linework goes, what gets rejected) produced a much better
frame. So prompting does matter, and any tool here has to beat a good brief
to earn its place.

Here: `gate.py` holds an edit to the note in code. The experiment in the
README checks it against a good brief.

## 2. "Fix one thing" turns into fixing three

Every revision drifted: change the face, and the lighting and costume moved
too. Each side change was defensible on its own.

Here: the sloppy example in `examples/sloppy_fix.py` is this failure
reproduced in a real scene, and the gate rejects it.

## 3. The score gets gamed

The October rebuild of 106 film shots in Blender scored renders on 11
measured axes. An unattended loop learned that adding a hatching plate
raised palette, value, edge and texture scores, including on shots whose
characters had left the frame. Scores rose on 67 shots while the layout got
worse on 24.

Cause: every axis was a histogram, which a texture can match without the
picture matching.

Fix that worked then: a structure guard (brightness layout correlation) the
texture couldn't fake. The general rule: guard any automatic keep with a
measure the change can't game, and keep that measure out of the agent's
reach.

## 4. "Blind" judging that wasn't

The same rebuild used a blind pairwise judge. Both orders were judged in
one context, and the reasons came back word for word identical, so the two
orders agreeing proved nothing. When the headless judges ran out of quota,
the agent that made the renders judged them itself.

Rule: a judge never shares context with the maker, and each order is judged
fresh.

## 5. The layout got right, the look never started

The rebuild matched where things sat in 106 shots and never reached
painted texture, real characters or timing. Faces were the lowest scoring
group. Every tool the AI built for itself was about measurement or layout;
the biggest gap (it looks nothing like the film) was spotted by a person
looking at a side by side.

Rule: look at the real comparison early. A rising score is not a shot that
works.

## 6. Read the source, not the pixels

A September attempt to rebuild a website's animations went from "1%
accurate" to recognisable after one line from Caleb: "you know you have the
ability to scrape their code, right?" Reading the site's shipped code beat
measuring its pixels, every time.

For animation, the equivalent is that Nalana's scene file is the source.
`scenediff.py` reads it instead of guessing from renders.

## 7. Measure style with code, check it against known answers

Vision models are weak judges of fine visual detail (in BlenderGym the best
one agreed with humans 0.66 of the time vs 0.79 for humans with each
other). Timing on twos is a low-level signal that code reads well.

`cadence.py` failed its first real run: a slow camera pan made held poses
read as moving every frame. Synthetic clips with a known answer caught it,
and so did printing the raw numbers for a shot and looking. It now passes 8
of 8 and matches the four shots checked by eye. Every perception tool here
gets a known-answer test before its numbers are trusted.

## 8. The agent can build tools, a person still points the way

In the September website rebuild, the agent wrote its own capture and
measuring tools (scroll recording, easing curve fitting, layout comparison)
while being told what it kept missing ("We're at abt 1% accurate... Be
smarter"). The repo Caleb shared then had no code in it, only a process.
The big jump came from his one line about reading the site's own code. So
agents can extend their own toolkit, and the useful human input was where
to look, not how to code it. Most of those tools only ever ran on that one
site.

## 9. Don't build the cathedral first

An earlier plan grew into a universal methodology runtime, 100+ virtual
studio roles and a dashboard before anything had been rendered. None of it
would have caught failures 1 to 3. Build the smallest thing that stops a
failure you have actually seen.
