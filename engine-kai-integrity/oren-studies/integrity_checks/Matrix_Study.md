# Q216D dual-representation hypothesis on integer matrix multiplication

Itoshiro Zuna LLC | Research notes | December 14, 2026

## Decision

For these matrices, retain direct multiplication plus a weighted projection. Neither the mirror weights nor a purpose-built dual calculation demonstrated a performance or coverage advantage. The Q216D-specific benefit inside its native engine remains a separate question. This study does not establish novelty or encryption strength.

## 1. Same faulty results, same projection budget

For C = AB check A(BW) = CW. W has two columns. All fixed two-column checks use the same three NumPy matrix products and exact equality. Fixed weights are prepared once. Fresh variants include generating weights. The two-sided checksum compares row and column sums separately. This is a detection benchmark, without correction or replicated hardware. Matrices are signed int64 of order 108 or 216 with independent entries from -8 to 8. Bounds in the script keep operations within range. Timings do not transfer to optimized floating-point BLAS, GPUs or model training.

I chose squared mirror weights to test one concrete implementation. The supplied Q216D work did not prescribe a matrix transform. Local weights use d² and (10-d)² with d repeating from 1 to 9. Global weights use j² and (n+1-j)². Standard controls use (1,j), (1,j²), row and column sums, or two independent integer weight vectors. The fixed random matrix is reused. Fresh binary projections implement two Freivalds-style trials.

Each dataset has 30 matrix pairs per size, ten injections per family per pair, 600 attempts per family pooled. Each harness also tested 600 clean outputs with zero rejections. Those include repeated checks on the same matrices. The primary run and exploratory follow-up used separate seeds. Changes are synthetic output perturbations, with no assumed frequency in real hardware.

| Initial run, caught out of 600 | Local nine | Global mirror | Linear | Square | Row and column | Fixed random |
|---|---:|---:|---:|---:|---:|---:|
| One entry |600|600|600|600|600|600|
| Opposite changes at reflected columns |538|600|600|600|600|600|
| Opposite changes nine columns apart |0|600|600|600|600|600|
| Four corners with balanced signs |538|600|600|600|0|600|
| Adjacent 1, -2, 1 |600|600|0|600|600|600|
| Adjacent 1, -3, 3, -1 |192|0|0|0|600|600|
| Mirror-specific four-entry cancellation |600|0|600|600|600|600|
| Dense row of random signs |600|600|599|600|600|600|

At order 216 the initial medians were 118.9 microseconds global mirror, 118.5 square, 118.7 fixed random, 123.3 row and column, 134.2 fresh integer and 4169.1 repeat plus compare. At order 108 global mirror took 48.2 versus 47.7 fixed random. Raw quartiles are in the JSON. Each run used 160 measured clean checks per method after ten warmups in shuffled order. Small timing differences do not demonstrate superiority.

### Why the mirror check is a weighted checksum

Set a=j², b=(n+1-j)². The sum a+b is symmetric and the difference a-b equals (n+1)(2j-n-1). Thus checking both is equivalent to checking a+b and 2j-n-1. This change of basis is invertible over the rationals. The script asserts identical decisions. Every pair of quadratic weights also cancels a third finite difference away from discontinuities. Local weights repeat after nine columns, so equal and opposite errors there always cancel.

### Fresh matrices and changed weight order

The follow-up permutes the first half of column labels and reflects the second half to preserve mirror pairs. The paired permutation caught all 4800 injected changes across eight selected families. The linear and square controls with that same permutation and the fixed random control also caught all 4800. Fresh integer projections did too. The result supports varying column labels on this test set. No distinct mirror advantage emerged. The permutations were chosen after seeing the first study.

Every fixed two-column W admits a nonzero error row e with eW=0 when n exceeds two. For three independent-of-data column positions the code takes a cross product of the two restricted weight vectors, checking the result with arbitrary-precision integers. See counterexamples in matrix_holdout.json. These separate constructed misses are excluded from the 4800 figure. Fresh weights have different blind directions and still require the original inputs to be trusted.

## 2. Building dual representations into the computation

For each nine-column block of B, pair 1 with 9, 2 with 8, 3 with 7 and 4 with 6. Leave column 5 unchanged. Replace each pair by its sum and difference, compute the product once in this basis, decode with integer division by two, then re-encode and compare. This is a proposed adaptation of VOID/VECTOR pairing. For the center there is no independent measurement. A second baseline checks the same decoded result with fixed random projections of the original inputs.

| Injection | Attempts | Decoded outputs changed | Re-encoding flags | Projection flags |
|---|---:|---:|---:|---:|
| Add 1 to a sum |200|0|200|0|
| Add 2 to a sum |200|200|0|200|
| Change center |200|200|0|200|
| Change decoded entry in a pair |200|200|200|200|
| Change B before encoding, keep trusted copy |200|200|0|200|

The one-unit sum edit breaks parity but rounds back to the original output. Two units preserve parity and change both outputs. The 200 harmless flags are evidence of internal inconsistency, not successful detection of a wrong decoded product. All clean decoded matrices equaled direct multiplication. These fault classes were selected to probe specific limits. Pooling them does not estimate field reliability.

| Order | Direct | Direct plus projection | Paired plus re-encoding | Paired plus both |
|---|---:|---:|---:|---:|
| 108 |718.35|763.25|916.10|941.55|
| 216 |4351.20|4508.50|5033.65|5095.00|

End-to-end median microseconds over 100 measured clean frames per size after ten warmups. Costs include array copies, encoding and decoding in the paired implementations. This experiment measures actual unequal costs separately from the matched projection study. It is one Python implementation and does not exclude faster designs.

## Reproduce

Use Python 3.14.3 and NumPy 2.4.4 as tested. Extract into a new directory and run with assertions enabled. JSON files are regenerated. Timings will vary.

~~~text
python matrix_dual.py
python matrix_holdout.py
python paired_product.py
~~~

## Background

- [Huang and Abraham, Algorithm-Based Fault Tolerance for Matrix Operations, 1984](https://people.bordeaux.inria.fr/gaupy/ressources/teachings/2019/algo_hpc/articles-2019/abft.pdf)
- [MIT notes on randomized verification of matrix products](https://classes.csail.mit.edu/6.856/current/Notes/n11-fingerprint.html)

This is a benchmark of selected designs, not a systematic literature review. No external code or private project data were sent to the cited sources.
