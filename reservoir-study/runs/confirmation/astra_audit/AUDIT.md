# Q216D reservoir audit | 21 December 2026
Nicolas B. Quiroz, MD | Private research review

Confirmation record af6e446e3e098d0a2b371569ac7c0f5dcac0f51d1f56a4a68ac17f3fa2a2683f. Frozen code, calibration lock and secret commitment checked. The wrapper handles AR keys and checkpointing. Prior visibility of results cannot be established from hashes.

Finding 1 passes. Finding 2 fails. Finding 3 was gated off. See reservoir_log.txt for NARMA-10 means and fractional gains with paired 95% intervals from 10,000 bootstrap samples of 40 seeds. Comparator means and intervals use recorded scores. Only full Q216D predictions were rescored against regenerated targets.

frozen/driver.py lines 126-127 and 373-374 save several arms under a seed-only key. The delivered predictions for 0-2 match cons4. Keep the original and distribute the reconstructed file separately with this disclosure. Export full only in future or key by both arm and seed. All 40 corrected scores match within 1e-6. The CSV describes the ORIGINAL export.

With Python and NumPy in this directory, run python -B recover_vectors.py ROOT i for each i in 0, 1, 2 then python -B reservoir_verify.py ROOT. ROOT is the original reservoir-study directory. No secret included.

frozen/PROTOCOL.md line 64 specifies squared correlations. frozen/driver.py lines 139-151 use clipped predictive R-squared with a permutation adjustment for degree totals. Report separately and recompute MC40 from lag predictions before claiming the specified measure. The recorded ESN360 degree-two total of 64.36 excludes degree three (36.05). Poor linear decoding does not prove information destruction.
