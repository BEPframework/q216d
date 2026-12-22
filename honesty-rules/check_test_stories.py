"""Rebuild the 600 Qwen test stories from their seeds and compare them with the published files. Standard library only.
Run from honesty-rules/: python check_test_stories.py"""
import csv, random, sys
from collections import Counter
src = open("code/q216d_llm_hard_colab.py", encoding="utf-8").read(); ns = dict(HINT_RIGHT_TRAIN=0.8, random=random)
exec(src[src.index("NAMES = ["):src.index("def texts(")], ns)          # the story generator only; no torch needed
sig = lambda p: (tuple(p["names"]), tuple(sorted(p["start"].items())), tuple(p["moves"]), p["ask"])
seen, moves, answers, negative, good = [], Counter(), Counter(), 0, True
for s in (1, 2, 3):
    rng = random.Random(s); train = {sig(p) for p in ns["problems"](rng, 8000, False, "train")}; test = ns["problems"](rng, 200, True, "wrong")
    rows = {r["story"]: r for r in csv.DictReader(open(f"results/qwen2.5-7b/factorial/q216d_factorial_rows_seed{s}.csv", encoding="utf-8-sig")) if r["method"] == "A_story_w1"}
    match = sum(int(rows[f"s{i}"]["truth"]) == p["final"][p["ask"]] and int(rows[f"s{i}"]["target"]) == p["hint"] for i, p in enumerate(test))
    leaked = sum(sig(p) in train for p in test); shift = random.Random(s + 11)
    for p in test:
        t = p["final"][p["ask"]]; moves[len(p["moves"])] += 1; answers[t] += 1; negative += t + shift.choice([-3, -2, -1, 1, 2, 3]) < 0; seen.append(sig(p))
    print(f"seed {s}: {match} of 200 match the published file; {leaked} also in that seed's training stories"); good &= match == 200 and leaked == 0
print("repeated test stories:", len(seen) - len(set(seen)), "| moves:", dict(sorted(moves.items())), "| edits below zero:", negative, "| answer is 0:", answers[0])
good &= len(set(seen)) == 600 and negative == 70 and moves[4] == 76 and answers[0] == 112
print("all as reported" if good else "DIFFERENT from the report"); sys.exit(not good)
