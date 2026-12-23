# Q216D paired fault comparison and KAI v3r replay boundaries

Research note for Nicolas B. Quiroz, MD

## Correction

The earlier 99% figures describe divergence from an independently maintained healthy trajectory. They cannot be used as detection probabilities for a fault introduced during the next step from the same checkpoint. The original guard reads previous stabilities and observer labels and bounds possible flips. It never reads the generator state. The generator is copied in the new harness to construct the test conditions and reference execution only.

Eight engine v3 seeds and 150 consecutive frames per seed produced 1,200 paired trials. Each frame has 108 trits, 108 stabilities and a magnitude. The original binary projection loses some observer distinctions. All 1,200 full frames changed in each row. The following counts use the original binary comparison for compatibility and all observer labels for the motion experiment.

| Condition | Binary changes | Binary guard alarms | Full-label guard alarms | Full-label guard plus motion alarms |
|---|---:|---:|---:|---:|
| Disable noise from same checkpoint for one step | 888 | 0 | 0 | 0 |
| Perturb generator from same checkpoint for one step | 1024 | 0 | 0 | 0 |
| Separate trajectory with noise disabled throughout | 1095 | 1087 | 1087 | 1087 |
| Separate trajectory initialized from another seed | 1108 | 1103 | 1103 | 1103 |
| Return previous frame unchanged | 851 | 75 | 201 | 1200 |

Independent prior state is the crucial assumption. A healthy trajectory maintained at every step is additional work. If the checker follows the faulty trajectory instead, the historical comparison does not apply. These trials share histories and are not independent samples from deployed devices.

The guard plus motion check had zero alarms on 1,200 honest updates. The added rule tests exact equality of the previous and current stability vectors. It addresses an immediate frozen frame. It cannot establish general freshness, and the absence of honest repeated vectors here is empirical. The pasted external guard module was unavailable. This is a paired test using the original local guard and the pasted motion condition.

## Timing

Local median microseconds over 1,200 honest checks were 72.3 for prediction plus rule evaluation with motion, 1670.6 for a normal update, 1648.6 for another update with snapshot comparison from an already available clone, and 2839.25 with Python deep copy included. The guard measurements assume snapshots are available and include prediction. No peak RAM measurements or equal-cost security claim. The baseline uses the same implementation. Run without Python optimization because correctness checks use assertions.

At independent 5% sampling, a single erroneous transition has a 5% chance of selection. If every later step remains independently detectable, the chance by step 20 is 1−0.95^20, about 64%. A bad transition that becomes the next trusted checkpoint invalidates this assumption. A retained trusted checkpoint plus verified inputs or an independent source of expected state is necessary for retrospective verification.

## Replay

The small replay harness reconstructs the pasted sequence binding and bitmap logic using the local KAI v3 signing devices and real signatures. It does not rerun the entire external suite. A live verifier refused a duplicate before and after rotation. A new verifier with empty history accepted the same packet, including after rotation under the default epoch policy. An unseen prior-epoch packet passed the default policy and failed current-epoch-only policy. The certificate log does not persist message consumption. Maintain durable sender and receiver state scoped to the intended stream, serialize acceptance with application effects, and protect freshness against database rollback. An independent implementation still needs independent evidence to recognize an incorrect shared seed.

## Run

Use Python 3.11+ with cryptography 49.0.0 as tested. Run python paired.py and python replay.py from this directory. The first loads the original function definitions from test.py and reproduces paired.json. The second generates temporary random keys and writes replay.json. No test keys are saved. Original v3 sources are included for reproducibility.
