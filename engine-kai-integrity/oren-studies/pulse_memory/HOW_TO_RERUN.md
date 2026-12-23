The state snapshots (`states.npz`, about 11 MB per timing) are left out. Rebuild them from a clean folder outside this one:

    python PATH/pulse_memory/replicate.py PATH/reservoir-study/q216d_fixed.py

Use the engine in `reservoir-study/` (SHA-256 b9c88e07...), not the one in `engine-kai-integrity/code/`. Needs numpy. Rerun on 22 December 2026: all five result files matched, in about 30 seconds. Without the engine argument the script looks for the missing snapshots and stops.
