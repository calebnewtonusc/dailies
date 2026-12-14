# How to tell if any of this helps

Every check in this repo has to beat the simple option, or it goes. These
are the comparisons, written so someone else can run them and get the same
answer.

## The question

When an AI fails at a creative step, the fix could be any of these, and
they cost very different amounts to build:

1. A better prompt.
2. Better context or reference images.
3. An existing skill or plugin.
4. Existing software (a Blender feature, a Palmier tool).
5. Letting the agent see more of the workspace (scene state, timeline).
6. A tool the agent builds for itself.
7. A check in code on the artifact (what this repo adds).
8. Something new entirely.

We want the cheapest one that works for each failure. A check only belongs
here if 1 to 5 were tried and didn't do the job.

## The arms

Same model, same task, same scene, same number of tries and roughly the
same tokens and renders in every arm.

- **A. Default agent.** Nalana's agent (or Claude Code with the Blender
  MCP) and the note, nothing else.
- **B. Detailed brief.** A with a written brief of the kind that worked best
  for us: exact facial planes, hair as sculpted volumes, where line goes and
  where it doesn't, which surfaces get which texture, what gets rejected.
- **C. Existing skills.** A with the best existing skills for the job
  (Palmier's skill pack, a Blender skill, a design-process skill).
- **D. Brief plus checks.** B with the checks here running after every
  edit, and a failed check sends the agent back with the reason.
- **E. Brief plus checks plus agent-built tools.** D, and the agent may
  write and validate its own measuring tools when it hits something it
  can't check (see "Agents building their own tools" below).

## What gets measured

Measured by code the agent can't see or change:

- Did the edit stay inside the note (gate result)?
- Did approved assets stay the same across shots (snapshot compare)?
- Timing and color against the reference (cadence, palette tools), only
  where those tools pass their known-answer tests.
- Number of tries, tokens, renders, minutes.

Judged by people:

- Blind side by side: which version better answers the note? Each pair is
  shown twice in swapped order, to a judge who didn't make either version
  and can't see which arm made which.
- Did the shot get better, not just stay in bounds? A check can pass on a
  worse picture.

## Rules, from things that went wrong before

- The judge never shares context with the maker. Each order is judged
  fresh. (Our earlier "blind" judge saw both orders in one context.)
- Any automatic keep is guarded by a measure the change can't fake. (A
  hatching overlay once raised the score on shots with no characters left.)
- Compare at matched compute. In the tool-making papers, gains often
  shrank to almost nothing once the baseline got the same budget.
- Report every run, including the ones where the brief won.
- Five or more runs per arm before saying anything.

## Experiment 1: revise to the note

20 notes on real Nalana scenes, mixed kinds: face, costume, lighting,
camera, timing. Each run through A to D.

Result table: for each arm, edits that stayed in bounds, edits a person
rated better than before, tries per accepted edit, cost. If B matches D on
both of the first two columns, the gate isn't needed for this step and we
say so.

## Experiment 2: match a reference style

Give the agent a reference clip and ask it to animate a short move in the
same timing. Arms A, B, E. Score with `cadence.py` on the result vs the
reference, and blind human preference. Tests whether a measured target beats
a described one ("animate on twos").

## Agents building their own tools

The website rebuild we did in September is the reason E exists. The agent
built real measuring tools (scroll capture, easing curve fitting, a layout
comparison) as the person kept pushing on what was wrong. The biggest jump
came when the person pointed it at a better source of truth: "you know you
have the ability to scrape their code, right?" The papers agree on when
this works: only where the new tool can be checked automatically.

So in arm E, every tool the agent builds must pass a test with a known
answer before its numbers count, the same way `cadence.py` had to pass 8
synthetic clips. We log how often each tool gets reused on later shots,
since a tool used once is just a longer prompt.
