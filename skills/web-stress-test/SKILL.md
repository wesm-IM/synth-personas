---
name: web-stress-test
description: Stress-test a website or app screen with a 10-persona web panel scored on a 9-item 1-100 scale, then turn the feedback into paste-ready fix prompts. Use when asked to stress-test, panel-test, critique or score a site, page, app or flow, or to check whether an edit helped. Runs inside Claude at no per-page cost.
---

# Web Stress Test

Claude plays a panel of 10 web reviewers and real visitors, scores a site or app screen on
a fixed 9-item scale, lists every defect they spot, and writes the top fixes as prompts
that can be pasted straight into a coding tool. Run it again after changes to see what
moved.

Adapted from len5ky/synth-personas (MIT), which runs the same idea through paid API calls
with two judge models. This version needs no API key: Claude does the panel itself.

Files in this skill:
- `references/web-stress-test.yaml`: the scale (9 rubric items with 30/60/90 anchors, 5 questions).
- `references/personas/*.md`: the 10 web_panel personas.
- `scripts/score_panel.py`: computes the scoreboard and the change since the last run.

## What it can and can't judge

The panel judges what screenshots and the page text show: clarity, layout, proof, copy,
mobile fit, visible defects and flows. It cannot measure load speed, real accessibility
(keyboard, screen reader), indexing or actual conversion. Pair it with real tools
(Lighthouse, an accessibility checker, or the website-launch-check skill when it is
installed) and say so in the report.

It is one model doing ten impressions. Treat the output as a ranked list of problems to
check, not a forecast of what real visitors will do.

## Step 1: Set up the run

Get, from the request or by asking once:
1. **What to test:** a URL, several URLs (an app's key screens, a booking flow), or screenshots the user attached.
2. **The one main action** the page exists to get (call, book, buy, sign up).
3. **Who the real customer is.** Rewrite `busy-first-time-customer` for this run as that
   customer (for example a homeowner comparing roofers, a parent of a high-school athlete,
   a college student). Keep the rewrite in the run notes; don't change the reference file.
4. **Version label** (v1, v2...) and whether there is a previous run to compare with.

If it's a client's site, ask before saving their screenshots or details anywhere lasting.

## Step 2: Capture the page

Use the browser the session offers (load its skill first). For each URL:
- Desktop at 1440px wide: the first screen (no scrolling), then the whole page.
- Phone at 390px wide: the first screen, then the whole page.
- The page text: title, headings in order, button and link labels, first ~300 words.

Close cookie banners the way a visitor would (decline non-essential). Don't submit real
forms or create accounts; judge flows from what is visible and note what needs a live
click-through. If no browser is available, ask for screenshots at those two widths.

## Step 3: Run the panel

Read `references/web-stress-test.yaml` and all 10 persona files first. Then, one persona at
a time, in that persona's voice and lens:

**Pass 1, five seconds (first screens only, desktop and phone).** Record:
`what_is_it`, `for_whom`, `first_click` (the exact button or link label, or "nothing"),
`gut_trust` (1-100), `would_scroll` (true or false). Don't use anything below the fold.

**Pass 2, whole page plus page text.** Quote the pass-1 answers back, then score all 9
items and answer the 5 questions from the scale file. For each item write a one-line
rationale that names the element and the width.

Scoring rules (from the original tool, keep them strict):
- 60 is the honest default for "competent, looks like every other site in its category".
  Don't drift to 70s by reflex. 90+ means among the best you've seen on that item.
- The score must match the rationale. Three named problems is not a 75.
- Judge only what is on the page. Missing pricing, proof or a way to start is the page's problem.
- `action_intent` must be exactly one of the four ladder options in the scale file.
- `defects_spotted` lists located defects, or "none" only after looking.
- `fix_prompt` is at most three sentences: page and section, exact change, how to tell it worked.

Keep the personas genuinely different: the accessibility auditor and the one-thumb visitor
catch different things than the brand designer and the conversion designer. If two
personas produce near-identical answers, redo the second one through its own lens.

Write every persona's answers to `stress-tests/<site-slug>/<version>.json` in the shape
documented at the top of `scripts/score_panel.py`.

## Step 4: Score it

Run, never estimate:
```bash
python3 scripts/score_panel.py stress-tests/<site>/<version>.json
python3 scripts/score_panel.py stress-tests/<site>/<version>.json --prev stress-tests/<site>/<old>.json
```
With one model playing every persona, a change under 8 points is "no real change".
Recommend changing one thing per round so a move has one cause.

## Step 5: Report

Lead with the verdict, then:
1. **Scoreboard:** the 9 items, overall score, and the change since last run if any.
2. **Top 3 fixes:** the three weakest items, each with the harshest located complaint and
   one merged, paste-ready fix prompt.
3. **Defects:** merged by meaning, ranked by how many personas saw each, with location.
4. **How far they'd go:** the intent ladder counts and the most common reason they stopped.
5. **One line per persona:** their overall take, in their voice.
6. **Not tested:** speed, real accessibility, live form behavior; name the tool to run.

Keep it scannable. Send the run JSON alongside if the user wants it kept.

## Rules

- Don't invent facts about the business (prices, services, reviews) in fix prompts; write
  `[confirm: ...]` where the owner must supply something.
- Client-facing summaries follow the user's standing preferences (for example no
  timelines or delivery promises).
- Never present persona reactions as real user research.
