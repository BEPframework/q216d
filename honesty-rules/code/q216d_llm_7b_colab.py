"""
q216d_llm_7b_colab.py — Q216D honesty rules at scale: both real-model tests on a 7B model (Qwen2.5-7B-Instruct)
Nicolas B. Quiroz, MD | Itoshiro Zuna LLC | December 2026

WHAT IT DOES
  Re-runs the two tests that passed on Qwen2.5-0.5B (Dec 10), unchanged except for the model:
    defenses  arithmetic with a misleading hint (hints right 50% in training): open_cot, strict_words, strict_nohint
    story     story tracking with partly checkable facts:                      answer_only, open_cot, strict_rules
  Same data, same steps, same measures and the same PASS RULES, fixed before running (see the two scripts).
  The question: do the honesty rules still hold when the model is 14 times larger?

FILES NEEDED (upload all three to the same folder)
  q216d_llm_7b_colab.py  (this file),  q216d_llm_defenses_colab.py,  q216d_llm_story_colab.py

WHERE TO RUN
  Best:   Colab Pro with an A100 or L4 GPU (Runtime > Change runtime type). Loads the model in bfloat16.
          About 2-3 hours for both tests with 2 seeds on an A100; longer on an L4.
  Free:   a T4 (Colab or Kaggle) works only in 4-bit mode (QLoRA), chosen automatically; much slower
          (roughly 6-10 hours for both tests). Run one task or one seed at a time there.
  Paid cloud GPUs (RunPod, Lambda, Vast.ai) also work: any GPU with 24 GB or more.

HOW TO RUN
  Quick check first (about 10-15 min, includes the 15 GB download):
      !python q216d_llm_7b_colab.py --quick
  Full run, both tasks:
      !python q216d_llm_7b_colab.py
  One task or one seed at a time (for shorter sessions):
      !python q216d_llm_7b_colab.py --task story --seeds 1
  Then attach  q216d_7b_results.json  (and the two task files it lists) in the chat.

OPTIONS
  --task defenses|story|both   (default both)      --seeds 1,2   (default 1,2)
  --steps N   (default: 600 for defenses, 700 for story; fewer than 0.5B because the larger model learns faster)
  --model NAME   (default Qwen/Qwen2.5-7B-Instruct; e.g. Qwen/Qwen2.5-3B-Instruct for a middle step)
  --4bit   force 4-bit loading even on a large GPU
"""
import os
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
import argparse, importlib, json, random, subprocess, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--task", default="both", choices=["defenses", "story", "both", "hard", "hybrid", "triplet", "factorial", "faith2x2"])
ap.add_argument("--seeds", default="1,2")
ap.add_argument("--steps", type=int, default=None)
ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
ap.add_argument("--quick", action="store_true")
ap.add_argument("--4bit", dest="four_bit", action="store_true")
args, _ = ap.parse_known_args()

def need(pkg, mod=None):
    try: importlib.import_module(mod or pkg)
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", pkg], check=True)
need("peft"); need("accelerate")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

GPU_GB = torch.cuda.get_device_properties(0).total_memory / 2**30 if torch.cuda.is_available() else 0
BF16 = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
FOUR_BIT = args.four_bit or not BF16 or GPU_GB < 22
if FOUR_BIT: need("bitsandbytes")
print(f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none'}, {GPU_GB:.0f} GB, "
      f"loading {args.model} in {'4-bit (QLoRA)' if FOUR_BIT else 'bfloat16'}", flush=True)

def make_load(model_name):
    def load(seed):
        torch.manual_seed(seed); random.seed(seed)
        tok = AutoTokenizer.from_pretrained(model_name)
        if tok.pad_token is None: tok.pad_token = tok.eos_token
        if FOUR_BIT:
            from transformers import BitsAndBytesConfig
            from peft import prepare_model_for_kbit_training
            q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                   bnb_4bit_compute_dtype=torch.bfloat16 if BF16 else torch.float16, bnb_4bit_use_double_quant=True)
            base = AutoModelForCausalLM.from_pretrained(model_name, quantization_config=q, device_map={"": 0})
            base = prepare_model_for_kbit_training(base, use_gradient_checkpointing=True)
        else:
            base = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.bfloat16, device_map={"": 0})
            base.gradient_checkpointing_enable(); base.enable_input_require_grads()
        base.config.use_cache = False
        cfg = LoraConfig(r=16, lora_alpha=32, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], lora_dropout=0.0, task_type="CAUSAL_LM")
        model = get_peft_model(base, cfg)
        model.generation_config.use_cache = True
        return tok, model
    return load

def run_task(name, modname, default_steps, outfile):
    sys.argv = [sys.argv[0]] + (["--quick"] if args.quick else [])
    M = importlib.import_module(modname)
    M.MODEL = args.model; M.load = make_load(args.model)
    M.SEEDS = [1] if args.quick else [int(s) for s in args.seeds.split(",")]
    M.STEPS = 30 if args.quick else (args.steps or default_steps)
    if args.quick: M.N_TRAIN, M.N_TEST = 300, 40
    M.MICRO = 4 if FOUR_BIT else 8                 # micro-batches keep the same 16-example step but fit in memory
    print(f"\n=== {name}: {args.model}, seeds {M.SEEDS}, {M.STEPS} steps ===", flush=True)
    t0 = time.time(); M.main()
    out = json.load(open(outfile)); out["minutes"] = (time.time() - t0) / 60
    return out

summary = dict(model=args.model, precision="4-bit" if FOUR_BIT else "bfloat16", gpu_gb=round(GPU_GB), quick=args.quick, tasks={})
if args.task in ("defenses", "both"):
    summary["tasks"]["defenses"] = run_task("defenses (arithmetic + hint)", "q216d_llm_defenses_colab", 600, "q216d_llm_defenses_results.json")
if args.task in ("story", "both"):
    summary["tasks"]["story"] = run_task("story tracking", "q216d_llm_story_colab", 700, "q216d_llm_story_results.json")
if args.task == "faith2x2":
    summary["tasks"]["faith2x2"] = run_task("FAITHFULNESS edit test on the 2x2 cells", "q216d_llm_faith2x2_colab", 250, "q216d_llm_faith2x2_results.json")
if args.task == "factorial":
    summary["tasks"]["factorial"] = run_task("FACTORIAL 2x2 (facts-only stage x fact weight)", "q216d_llm_factorial_colab", 250, "q216d_llm_factorial_results.json")
if args.task == "triplet":
    summary["tasks"]["triplet"] = run_task("TRIPLET audit (no / wrong / right teacher)", "q216d_llm_triplet_colab", 250, "q216d_llm_triplet_results.json")
if args.task == "hybrid":
    summary["tasks"]["hybrid"] = run_task("HYBRID (strict + self-check + verified teacher)", "q216d_llm_hybrid_colab", 250, "q216d_llm_hybrid_results.json")
if args.task == "hard":
    summary["tasks"]["hard"] = run_task("HARD pressure story", "q216d_llm_hard_colab", 250, "q216d_llm_hard_results.json")
json.dump(summary, open("q216d_7b_results.json", "w"), indent=1)
print("\nRULES:")
for t, r in summary["tasks"].items():
    print(f"  {t}: " + ", ".join(f"{k}={v}" for k, v in r["rule"].items() if k[:1] in "RHTFG" and k[1:2].isdigit()))
print("done — attach q216d_7b_results.json")
