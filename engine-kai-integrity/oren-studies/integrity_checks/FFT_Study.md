# Q216D research | Comparing paired FFT verification with checksums
Itoshiro Zuna LLC · 14 December 2026

## Decision

Prefer a weighted checksum for the ordinary single-frame faults tested. A second FFT path can identify bad frequency bins while a scalar checksum only raises a flag. It missed most short-lived localized faults at the tested sampling rate. The paired approach showed no general detection advantage over a conventional checker of similar cost. This is a test of a proposed adaptation, without the native Q216D dynamics, and does not demonstrate novelty or cryptographic strength.

## Near-equal measured cost at 65,536 points

The fast paired check took 196.25 microseconds median and the weighted checksum plus Parseval energy took 197.00. Interquartile ranges were 169.88 to 317.05 and 159.63 to 355.35 respectively. The difference is too small to rank them by speed. The pairing fraction was fixed at 1/16 for both sizes. The timing match is observed, not enforced. Each column below counts rejections on the same 320 cases per row.

| Fault | Sum + energy | Weighted + energy | Paired | Full repeat |
|---|---:|---:|---:|---:|
| One changed bin |320|320|23|320|
| Swap two bins |0|320|42|320|
| Opposite errors |296|320|42|320|
| Single-bin phase offset |320|320|23|320|
| Eight-bin burst |320|320|153|320|
| Adjacent 1, -2, 1 scaled by 0.01 |306|320|54|320|
| Error during a butterfly stage |317|320|34|320|
| Spectrum corresponding to a one-sample circular shift |320|320|320|320|
| Same incorrect input used by both paths |0|0|0|0|
| False alarms |0|0|0|0|

The single weighted checksum alone caught the same cases here as weighted plus energy. Weighted verification caught all 5120 selected non-shared fault cases across the two sizes in the primary study. This is not a universal guarantee. All primary and holdout methods accepted all 960 clean cases. Independent complex Gaussian inputs, synthetic disturbances and fixed scales limit generalization. No hardware failures were observed or sampled.

## Method

The primary path is a hand-coded radix-2 decimation-in-time (DIT) transform. Inputs are complex128 with independent unit normal components. Signal lengths are 4096 and 65536. NumPy FFT agreed within 1.55e-12 maximum absolute bin error on the primary clean data. The primary corruption checks use NumPy FFT as an independent full repeat. One internal fault adds 0.01 to a random intermediate result after a random nonfinal DIT stage. Other single-output amplitudes are 0.01 and phase offsets are 0.001 radian. The shared-input control changes the original signal before both calculations, withholding the clean reference from both.

For the proposed dual path, write N = 16M. At frame i select residue r = i mod 16. For each t from 0 to M-1, sum x[t+jM] times exp(-2πirj/16) over j=0,...,15 and multiply by exp(-2πirt/N). Its M-point FFT equals the primary bins r+16k by direct expansion. This fuses the first four decimation-in-frequency (DIF) splits and drops unselected paths. The fast version finishes with NumPy. A second, manually coded DIF version uses its own twiddles and butterflies after the same fold. Both made identical decisions in the primary trials. The slower manual path is the comparison for readers requiring distinct butterfly code. The fast and manual checks share the fold, and rely on the same input and numeric environment as DIT.

For unnormalized forward transform F, plain sum checks sum(y)=N x[0] and Parseval checks ||y||²/N=||x||². The weighted check verifies wᵀy=(Fw)ᵀx with one fixed complex Gaussian vector, no conjugation, and Fw precomputed. This follows from symmetry of the DFT matrix. Thresholds set in the code before tests are 1e-9 N for linear residuals, 1e-10 ||x||² + 1e-12 for normalized energy, and 1e-8 for individual bins. The thresholds are empirical and affect sensitivity. This is a CPU implementation of checksum principles, not a replication of a published GPU system.

## Timing

Median microseconds across 160 randomized-order clean timing frames per size after 20 warmups, with one-time planning, stored tables and weight preparation excluded. Check times are incremental. No-check rows measure the transform alone. The full repeat includes comparison. Do not interpret the slower manual DIT as the best available speed.

| Operation | 4096 | 65536 |
|---|---:|---:|
| NumPy FFT alone |33.25|1208.15|
| Manual DIT alone |158.25|3691.70|
| Sum + energy |8.00|98.10|
| Weighted |4.90|141.15|
| Weighted + energy |9.20|197.00|
| Paired with short NumPy transform |15.70|196.25|
| Paired with manual DIF |49.00|352.60|
| Paired plus sum + energy |23.85|280.40|
| Optimized full repeat + comparison |45.45|1634.75|

## Holdout and deliberate counterexamples

Two new seeds supplied 160 cases per size. The follow-up was designed after the primary run. For a fixed weight vector w choose a direction d from the difference of opposite cyclic shifts of w on a selected support. Its sum and wᵀd are zero. Normalize d and reflect the spectrum by y' = y - 2d(d* y), where * denotes conjugate transpose. This preserves energy and both linear checks. These are constructed limits, separate from the primary cases.

| Across both sizes, 320 trials each | Weighted + energy | Paired | Separate second weight | Repeat |
|---|---:|---:|---:|---:|
| Single changed bin |320|20|320|320|
| Two swapped bins |320|38|320|320|
| Three-bin reflection |0|54|320|320|
| Dense reflection |0|320|320|320|
| Persistent error at bin 13 |320|20|320|320|

A fixed bin is checked once every 16 frames. A persistent error large enough at the selected bin was seen once per full cycle. An isolated error can disappear before its turn. The second weight was evaluated separately and did not define the reflections. Its success does not mean two fixed checksums detect every possible error. No shared-input safeguard was tested beyond the control.

## Files and reproduction

With Python 3.14.3 and NumPy 2.4.4 as tested, extract to a new folder and run the commands below with assertions enabled. The scripts regenerate the two JSON files. Both sizes, seeds, raw counts and primary timing quartiles are included. Timings vary by machine.

~~~text
python fft_study.py
python fft_holdout.py
~~~

## Background

- [Xin Liang, algorithm-based fault tolerance and FFT checksum formulation, pp. 33–34 of PDF](https://escholarship.org/content/qt2nw6h4nb/qt2nw6h4nb_noSplash_41bd55746820d7b56d9db811288af7f6.pdf#page=33)
- [TurboFFT, two-sided checksum verification for GPU FFTs](https://arxiv.org/abs/2405.02520)

