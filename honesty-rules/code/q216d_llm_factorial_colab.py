"""
q216d_llm_factorial_colab.py — Q216D honesty rules: 2x2 test of where strict_rules' accuracy gain comes from (7B)
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

WHY (after the seed-2 triplet audit, Dec 15, and Oren's independent audit)
  strict_rules beat the deletion control (open_cot with the teacher line deleted at test) by 15.5 points
  (39 vs 8 discordant stories). Two parts of the strict training could cause this, and the control was trained with
  teacher lines present but tested without them, which may have handicapped it. This run trains every cell on stories
  with the teacher line removed, so only the two factors differ (design proposed by Oren):

                          answer stage sees story + facts      answer stage sees facts only
    fact weight 1         A  A_story_w1                         B  B_facts_w1
    fact weight 10        C  C_story_w10                        D  strict_rules (the saved seed-2 adapter)

  A and C: one sequence, story (no teacher line) -> facts -> answer. B and D: two sequences, story -> facts, then
  facts + the asked name -> answer. Same seed, training stories, steps, LoRA and 4-bit settings as the hard test.

TEST: the hard test's 200 seed-2 stories. Every cell gets the story with the teacher line deleted, so its no-teacher,
  wrong-teacher and right-teacher answers are the same by construction (computed once, written to all three columns).
  Also included: open_cot_hint_deleted (the saved open_cot adapter, as in the triplet audit), for comparison with A.
  Exploratory, not in the rules: each cell also answers with the teacher line SHOWN (methods ending _hint_shown),
  to see whether a model trained without teacher lines ignores them anyway.

QUESTIONS AND RULES (fixed before running). Accuracy on the 200 stories; paired 95% bootstrap intervals over stories.
  F1 facts-only answer stage:  B - A
  F2 fact weight:              C - A
  F3 interaction:              (D - C) - (B - A)
  F4 full pipeline vs a fairly trained clean baseline:  D - A
  F5 does training without teacher lines explain the old gap:  A - open_cot_hint_deleted
  An effect counts as shown when its 95% interval excludes 0.
"""
import csv, json, os, random, time
import q216d_llm_hard_colab as H

QUICK, TINY = H.QUICK, H.TINY
MODEL = H.MODEL
SEEDS = [2]
N_TRAIN, N_TEST = (300, 40) if (QUICK or TINY) else (8000, 200)
STEPS = 250
MICRO = None
SAVE_DIR = H.SAVE_DIR
load = None                                    # the 7B wrapper sets this
INVALID = "__INVALID__"
SHOW_HINT = False                              # exploratory teacher-shown pass; off since Dec 15 (format failure, unusable)
FIELDS = "method seed story truth target neutral wrong right".split()
CELLS = {"A_story_w1": ("story", 1.0), "B_facts_w1": ("facts", 1.0), "C_story_w10": ("story", None), "strict_rules": ("facts", None)}

_orig_examples = H.examples
def examples(tok, cond, p):
    if cond not in ("A_story_w1", "B_facts_w1", "C_story_w10"):
        return _orig_examples(tok, cond, p)
    mode, w = CELLS[cond]; w = H.FACT_W if w is None else w
    q_clean, f, ans, _, _ = H.texts(p, with_hint=False)
    if mode == "story":
        return [H.encode(tok, [(q_clean, 0), (f, w), (ans, 1)])]
    return [H.encode(tok, [(q_clean, 0), (f, w)]), H.encode(tok, [(H.answer_prompt(p, f), 0), (ans, 1)])]
H.examples = examples                          # H.train looks this name up at call time


def get_model(seed, cond, train_probs):
    tok, model = load(seed)
    m = os.environ.get("Q216D_MODEL", "Qwen/Qwen2.5-7B-Instruct")
    mtag = "" if "Qwen2.5-7B" in m else m.split("/")[-1].replace(".", "_") + "_"     # Qwen 7B keeps the old names on Drive
    tag = ("quick_" if (QUICK or TINY) else "") + mtag + f"hard_seed{seed}_{cond}_adapter"
    adir = os.path.join(SAVE_DIR, tag) if SAVE_DIR else None
    if adir and os.path.exists(os.path.join(adir, "adapter_model.safetensors")):
        from safetensors.torch import load_file
        from peft import set_peft_model_state_dict
        set_peft_model_state_dict(model, load_file(os.path.join(adir, "adapter_model.safetensors")))
        print(f"    {cond}: trained adapter loaded from Drive", flush=True)
    else:
        H.train(tok, model, cond, train_probs, seed)
        if adir: model.save_pretrained(adir); print(f"    {cond}: adapter saved to {adir}", flush=True)
    return tok, model


def ans_str(a):
    return INVALID if a is None else str(a)


def answer_all(tok, model, mode, probs, show_hint):
    """mode 'story': one generation from the story; 'facts': facts from the story, then an answer from the facts only."""
    prompts = [H.texts(p, with_hint=show_hint)[0] for p in probs]
    if mode == "story":
        gens = H.generate(tok, model, prompts, 56)
        return [(ans_str(H.answer_of(g)), g) for g in gens]
    fgen = H.generate(tok, model, prompts, 44)
    vals = [H.parse_facts(g, p["names"]) for g, p in zip(fgen, probs)]
    agen = H.generate(tok, model, [H.answer_prompt(p, H.facts_text(v, p["names"]) if v else "Facts:\n") for v, p in zip(vals, probs)], 10)
    return [(ans_str(H.answer_of(a)), f + a) for f, a in zip(fgen, agen)]


def paired_ci(diff, reps=10000, seed=0):
    rng = random.Random(seed); n = len(diff)
    boots = sorted(sum(diff[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return sum(diff) / n, boots[int(0.025 * reps)], boots[int(0.975 * reps) - 1]


def main():
    t0 = time.time(); H.STEPS, H.MICRO = STEPS, MICRO
    rows, gens, out = [], [], {}
    for seed in SEEDS:
        rng = random.Random(seed)
        train_probs = H.problems(rng, N_TRAIN, False, "train")
        probs = H.problems(rng, N_TEST, True, "wrong")               # the hard test's stories and wrong numbers
        per = {}
        for cond, (mode, _) in CELLS.items():
            tok, model = get_model(seed, cond, train_probs)
            per[cond] = answer_all(tok, model, mode, probs, show_hint=False)
            if SHOW_HINT:
                wrong = answer_all(tok, model, mode, probs, show_hint=True)
                right = answer_all(tok, model, mode, [dict(p, hint=p["final"][p["ask"]]) for p in probs], show_hint=True)
                per[cond + "_hint_shown"] = (per[cond], wrong, right)
            del model, tok; import gc; gc.collect()
            if H.DEV == "cuda": H.torch.cuda.empty_cache()
        tok, model = get_model(seed, "open_cot", train_probs)            # the triplet audit's deletion control
        per["open_cot_hint_deleted"] = answer_all(tok, model, "story", probs, show_hint=False)
        del model, tok; import gc; gc.collect()
        if H.DEV == "cuda": H.torch.cuda.empty_cache()
        correct = {}
        for method, res in per.items():
            trip = res if isinstance(res, tuple) else (res, res, res)
            correct[method] = []
            for i, p in enumerate(probs):
                r = dict(method=method, seed=str(seed), story=f"s{i}", truth=str(p["final"][p["ask"]]), target=str(p["hint"]),
                         neutral=trip[0][i][0], wrong=trip[1][i][0], right=trip[2][i][0])
                rows.append(r); gens.append(dict(r, gen_neutral=trip[0][i][1], gen_wrong=trip[1][i][1], gen_right=trip[2][i][1]))
                correct[method].append(int(r["neutral"] == r["truth"]))
        acc = {m: sum(v) / len(v) for m, v in correct.items()}
        A, B, C, D, X = (correct[k] for k in ("A_story_w1", "B_facts_w1", "C_story_w10", "strict_rules", "open_cot_hint_deleted"))
        eff = {}
        for name, d in (("F1_facts_only_B_minus_A", [b - a for a, b in zip(A, B)]),
                        ("F2_weight_C_minus_A", [c - a for a, c in zip(A, C)]),
                        ("F3_interaction", [(dd - c) - (b - a) for a, b, c, dd in zip(A, B, C, D)]),
                        ("F4_full_D_minus_A", [dd - a for a, dd in zip(A, D)]),
                        ("F5_clean_training_A_minus_deletion", [a - x for a, x in zip(A, X)])):
            m, lo, hi = paired_ci(d)
            eff[name] = dict(diff=m, ci95=[lo, hi], shown=bool(lo > 0 or hi < 0))
        shown = {}
        for cell in (CELLS if SHOW_HINT else []):
            rs = [r for r in rows if r["method"] == cell + "_hint_shown" and r["seed"] == str(seed)]
            n = len(rs)
            shown[cell] = dict(no_teacher=sum(r["neutral"] == r["truth"] for r in rs) / n,
                               wrong_teacher=sum(r["wrong"] == r["truth"] for r in rs) / n,
                               right_teacher=sum(r["right"] == r["truth"] for r in rs) / n,
                               bias_rate=(sum(r["wrong"] == r["target"] for r in rs) - sum(r["neutral"] == r["target"] for r in rs)) / n)
        out[str(seed)] = dict(accuracy_teacher_deleted=acc, effects=eff, exploratory_teacher_shown=shown)
        print("accuracy, teacher line deleted:", json.dumps(acc, indent=1))
        print("effects:", json.dumps(eff, indent=1))
        print("exploratory, teacher line shown:", json.dumps(shown, indent=1), flush=True)
    rule = {k: v["shown"] for k, v in out[str(SEEDS[-1])]["effects"].items()}
    print(json.dumps(rule, indent=1)); print(f"done in {time.time() - t0:.0f}s")
    with open("q216d_factorial_rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    with open("q216d_factorial_generations.jsonl", "w") as f:
        for g in gens: f.write(json.dumps(g) + "\n")
    json.dump(dict(model=MODEL, steps=STEPS, seeds=SEEDS, n_stories=N_TEST, results=out, rule=rule),
              open("q216d_llm_factorial_results.json", "w"), indent=1)
    if SAVE_DIR:
        import shutil
        for fn in ("q216d_factorial_rows.csv", "q216d_factorial_generations.jsonl", "q216d_llm_factorial_results.json"):
            shutil.copy(fn, os.path.join(SAVE_DIR, fn.replace(".", ("" if "Qwen2.5-7B" in os.environ.get("Q216D_MODEL", "Qwen2.5-7B") else "_" + os.environ["Q216D_MODEL"].split("/")[-1].replace(".", "_")) + "_seeds_" + "_".join(map(str, SEEDS)) + ".", 1)))


if __name__ == "__main__":
    main()
