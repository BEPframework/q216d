# Q216D Mathematical Integrity Engine
## Signed signals, aggregate verification and an external mixer experiment

Itoshiro Zuna LLC | Research prototype | 14 December 2026

**Recommendation.** Use signed mode for routine experiments where the stored signal and output channels are available. Use strict mode when a plausible R1 substitution or small R5 error matters. Keep an independently maintained generator record if the pre-step generator memory can be corrupted. None of these checks establishes cryptographic security or research novelty.

### What changed

The old snapshot contains trits and stabilities. Absolute drain loses the sign and the observer's own signal never enters its stability. The new verifier reads internal signals, grouped terms, complex density outputs, generator progress and the final complex result and magnitude. It requires a trusted previous snapshot, clock, generator state and 12 previous density magnitudes. This extra access is a material part of the gain.

Signed mode runs the prior aligned check. It predicts R2 through R9 with rounded fixed-point arguments and Python math functions, allowing two raw Q32 units of signal error. It checks that R1 is a legal escape count divided by 80. It uses the old pole for prediction and the new pole for routing. It rebuilds weighted terms from observed signals and checks rotated components within 1.01 raw units, then checks integer magnitudes and harmonic aggregation exactly. It also counts expected generator draws.

Strict mode additionally recomputes R1 once per active density and resolves small R5 disagreements with the engine's reference R5 routine. This fallback shares code with the engine. Neither mode is a wholly independent implementation. Strict still has tolerances, including for other representations. Default v3 only, 12 densities, zero boost, ordinary well-formed engine objects. No untrusted message parsing or persistence.

### Fault study

Twelve seeds 67200 to 67211, 100 steps each, with 12 starting offsets up to one million. Injected trials used every fourth checkpoint. Each cell counts detections out of 300 attempts, including internal faults that never changed the final magnitude. This denominator differs from earlier snapshot-only studies.

| Injection | Magnitude changed | Prior selective | Signed | Strict |
|---|---:|---:|---:|---:|
| R3 or R4 sign reversal |300|0|300|300|
| R5 plus 0.001 |300|0|300|300|
| R5 plus one Q32 unit |10|0|0|300|
| Different legal R1 count |277|121|121|300|
| R6, R8 or R9 plus 0.001, pooled |297|71|300|300|
| Wrong generator on one path |300|300|300|300|
| Same wrong generator on both paths |300|0|0|0|
| Final magnitude plus 100 units |300|0|300|300|
| Stored density real component plus 100 after aggregation |0|0|300|300|
| Stored dynamic subtotal plus 100 after aggregation |0|0|300|300|
| Generator state plus 100 after step |0|0|300|300|

The last three rows test consistency of stored fields after a step. The final-only check caught final magnitude and density real edits but missed every injected upstream signal fault. Internal mutations in the harness are compared with an immutable clean reference. A preliminary version compared the same mutable object for post-step edits. Those counts were discarded and the experiment rerun.

### Separate validation

Six new seeds 99801 to 99806 ran 100 steps each. Each fault below had 120 attempts. No false alarms occurred in either new mode across 1200 main and 600 validation clean steps. These are correlated trajectories, with no guarantee for other clock ranges, platforms or workloads.

| Injection | Signed | Strict | Strict with separate record |
|---|---:|---:|---:|
| Neighboring R1 escape count |49|120|120|
| R5 minus one Q32 unit |0|120|120|
| Sign reversal |120|120|120|
| Generator and checker input share wrong state |0|0|120|
| Separate record also corrupted identically |0|0|0|

The simulated record starts from a known good generator state and advances by counting draws from accepted clean transitions. It is an ordinary local variable. An independent trust boundary and rollback resistance remain engineering requirements for a deployment. The test demonstrates the value of an accurate reference, without demonstrating protected storage.

### Cost

Randomized order on 1200 honest frames, Python 3.14.3. Medians in microseconds were 4.60 final-only, 468.95 prior selective, 741.50 signed, 1190.15 strict, and 1897.15 for a synchronized second engine update. Signed consumed 39.1% of the second update and strict 62.7%. This is incremental checking time. Prior capture, storage, the separate record, and comparison after the timed second engine update are excluded. The prior checker here includes new snapshot extraction. Use within-run comparisons only. No hardware speed or energy claim follows.

### External test on synthetic signal mixing

Each of 2000 frames rotates 96 complex channels through one angle. The proposed total check compares the output sum with both the reported total and the rotation of the original sum. This follows from linearity. A second check adds a channel-index-weighted sum. Absolute tolerance is 1e-10. All methods accepted every clean frame.

| Fault, 2000 each | Per-channel magnitude | Signed total | Two sums | Repeat |
|---|---:|---:|---:|---:|
| Phase shifted 0.001 radian |0|2000|2000|2000|
| One sign reversal |0|2000|2000|2000|
| Reported total changed |0|2000|2000|2000|
| Two channels swapped |2000|0|2000|2000|
| Opposite equal changes |2000|0|2000|2000|
| Adjacent changes proportional to 1, -2, 1 |2000|0|0|2000|
| Shared wrong angle |0|0|0|0|
| Median microseconds |21.7|6.3|38.2|14.0|

The fast sum check is useful if the total is the deliverable. Where individual channel integrity matters, full repeat was faster than the weighted check and caught the balanced triple. In an application needing only the total, rotating the sum directly is also a valid simpler implementation. This synthetic example transfers one mathematical principle. It does not establish a unique advantage for Q216D or performance on production systems.

### Reproduction

Extract to a new directory. Run Python with assertions enabled from the extracted folder. No third-party packages are required. The JSON files will be regenerated, with machine-dependent timings. The previous checker imports calibration.json. The parent experiment's main routine is not required.

~~~text
python run_integrity.py
python holdout_integrity.py
python mixer.py
~~~

Minimal use on a known-good initial engine follows.

~~~python
from integrity import remember, verify
from q216d_fixed import Thruster
t = Thruster(216)
prior = remember(t)
t.update()
if not verify(prior, t, strict=True):
    raise RuntimeError("Reject transition")
~~~

The engine SHA-256 appears in integrity.json. The primary results are in integrity.json, holdout_integrity.json and mixer.json. The original engine is unchanged.
