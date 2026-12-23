# Q216D noise test — Nicolas's Gaussian noise envelope inside the engine (Dec 2, 2026)

Source of the method: EQ-P / SEQ-P / REQ-P Gaussian envelope exp(−2σ²(f − f0)²) used as a low-pass filter (Best Use of Equations.pdf, Understanding the Math.docx). Implemented as its time-domain dual: a causal Gaussian kernel, τ = 3 steps, integer weights. Script: q216d_gauss_filter.py; log: gauss_filter_log.txt. 6 thrusters, 400 steps, 3 seeds, workspace only. Random draws identical across variants.

Placements: **input** (random kick filtered before it enters stability); **readout** (flip decisions and heart pressures APP/VEP use filtered stability; state untouched); **both**.

| noise σ | filter | jitter (bridge on) | flips/100 (off/on) | bridge gain |
|---|---|---|---|---|
| 0.12 | none | 0.087 | 156 / 133 | +0.052 |
| 0.12 | readout | 0.086 | 145 / 122 | +0.059 |
| 0.12 | both | 0.071 | 158 / 134 | +0.060 |
| 0.36 | none | 0.174 | 134 / 132 | +0.003 |
| 0.36 | input | 0.094 | 165 / 161 | +0.007 |
| 0.36 | readout | 0.172 | 90 / 88 | +0.005 |
| 0.50 | none | 0.226 | 141 / 141 | +0.001 |
| 0.50 | input | 0.106 | 171 / 169 | +0.003 |
| 0.50 | readout | 0.223 | 73 / 72 | +0.002 |

Findings
- Input filter halves step jitter at high noise (−46% at 0.36, −53% at 0.50), but flips rise: the slow part of the noise passes the low-pass and holds dimensions under threshold longer.
- Readout filter cuts flips 33% (σ 0.36) and 48% (σ 0.50) and raises the bridge gain 12% at normal noise (+0.052 → +0.059).
- Neither restores a large bridge gain at high noise. Reason found: bridged stability does not fall with noise (0.426 → 0.462 → 0.483); the no-bridge baseline rises because noise causes more flips and each flip restores stability. The "gain" shrinks because the baseline is inflated by churn, not because the bridge fails. Mean stability alone is therefore a weak metric under noise; pair it with flips or a memory-retention measure.
- Earlier attractor test (q216d_attractor.py, same day): ungated pull to the network mean hurt (−0.12 without bridges); a heart-gated attractor kept the full bridge gain and cut flips ~19% at σ 0.12. No attractor reduced jitter.

Possible later additions: readout filter (filtered perception for flip and heart decisions) and heart-gated attractor.
