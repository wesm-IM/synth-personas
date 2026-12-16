#!/usr/bin/env python3
"""Turn one web-stress-test panel run into a scoreboard, and compare it with the last run.

Usage:
  python3 score_panel.py RUN.json                 # scoreboard for one run
  python3 score_panel.py RUN.json --prev OLD.json # plus change per item since OLD

RUN.json shape (written by Claude while it plays the panel):
{
  "site": "Blue Hawk Builders", "url": "https://...", "version": "v2", "date": "2026-12-16",
  "personas": [
    {"slug": "qa-breaker",
     "glance": {"what_is_it": "...", "first_click": "...", "gut_trust": 55, "would_scroll": true},
     "scores": {"first_glance_clarity": 62, "...": 0},
     "rationales": {"first_glance_clarity": "...", "...": "..."},
     "action_intent": "come back later",
     "what_stopped_you": "...",
     "defects_spotted": ["phone view: hero button cut off", "..."],
     "one_change": "...",
     "fix_prompt": "..."}
  ]
}
Every number is computed here, never estimated by hand.
"""
import json
import math
import statistics
import sys

ITEMS = [
    "first_glance_clarity", "visual_hierarchy", "next_step_clarity", "trust_and_proof",
    "brand_distinctiveness", "mobile_fit", "copy_specificity", "friction_and_flow", "craft_and_defects",
]
LADDER = [
    "leave", "come back later", "take a small step (browse more, learn more, try it)",
    "take the main action (call, book, buy, sign up)",
]
# One model plays every persona, so small moves are noise. Treat changes under this as "no change".
NOISE_POINTS = 8


def load(path):
    with open(path, encoding="utf-8") as f:
        run = json.load(f)
    if not run.get("personas"):
        sys.exit(f"{path}: no personas in run")
    for p in run["personas"]:
        missing = [i for i in ITEMS if not isinstance(p.get("scores", {}).get(i), (int, float))]
        if missing:
            sys.exit(f"{path}: persona {p.get('slug')} is missing scores for {', '.join(missing)}")
        if p.get("action_intent") not in LADDER:
            sys.exit(f"{path}: persona {p.get('slug')} has action_intent not on the ladder: {p.get('action_intent')!r}")
    return run


def item_stats(run, item):
    vals = [p["scores"][item] for p in run["personas"]]
    mean = statistics.fmean(vals)
    sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
    half = 1.96 * sd / math.sqrt(len(vals)) if len(vals) > 1 else 0.0
    return mean, half, min(vals), max(vals)


def paired_delta(run, prev, item):
    old = {p["slug"]: p["scores"][item] for p in prev["personas"]}
    diffs = [p["scores"][item] - old[p["slug"]] for p in run["personas"] if p["slug"] in old]
    if not diffs:
        return None
    return statistics.fmean(diffs)


def verdict(delta):
    if delta is None:
        return "n/a"
    if delta >= NOISE_POINTS:
        return "up"
    if delta <= -NOISE_POINTS:
        return "down"
    return "no real change"


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    run = load(args[0])
    prev = load(args[args.index("--prev") + 1]) if "--prev" in args else None
    n = len(run["personas"])

    print(f"# {run.get('site', 'Site')} {run.get('version', '')} ({n} personas, {run.get('date', '')})\n")
    head = "| Item | Score | Range | " + ("Change | Verdict |" if prev else "")
    print(head)
    print("|---|---|---|" + ("---|---|" if prev else ""))
    rows = []
    for item in ITEMS:
        mean, half, lo, hi = item_stats(run, item)
        rows.append((mean, item))
        line = f"| {item} | {mean:.0f} ± {half:.0f} | {lo:.0f}–{hi:.0f} |"
        if prev:
            d = paired_delta(run, prev, item)
            line += f" {d:+.0f} | {verdict(d)} |" if d is not None else " n/a | n/a |"
        print(line)
    overall = statistics.fmean(m for m, _ in rows)
    print(f"\nOverall: {overall:.0f}/100")
    if prev:
        prev_overall = statistics.fmean(item_stats(prev, i)[0] for i in ITEMS)
        print(f"Previous overall: {prev_overall:.0f}/100 ({overall - prev_overall:+.0f})")

    print("\n## Weakest three")
    for mean, item in sorted(rows)[:3]:
        print(f"- {item}: {mean:.0f}")

    print("\n## How far they'd go")
    for step in LADDER:
        c = sum(p["action_intent"] == step for p in run["personas"])
        print(f"- {step}: {c}/{n}")

    trust = [p.get("glance", {}).get("gut_trust") for p in run["personas"]]
    trust = [t for t in trust if isinstance(t, (int, float))]
    scroll = [p.get("glance", {}).get("would_scroll") for p in run["personas"]]
    if trust:
        print(f"\nFive-second gut trust: {statistics.fmean(trust):.0f}/100; "
              f"would keep scrolling: {sum(s is True for s in scroll)}/{n}")

    print("\n## Defects, by how many personas reported them")
    print("(Group near-duplicates by hand; counts here are exact-text matches.)")
    counts = {}
    for p in run["personas"]:
        for d in p.get("defects_spotted", []):
            if d.strip().lower() == "none":
                continue
            counts.setdefault(d.strip(), []).append(p["slug"])
    for d, who in sorted(counts.items(), key=lambda kv: -len(kv[1])):
        print(f"- ({len(who)}) {d}  [{', '.join(who)}]")


if __name__ == "__main__":
    main()
