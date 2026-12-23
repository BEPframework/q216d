# First connected Q216D-inspired controller candidate

## Outcome

A new paired-filter controller now receives measured energy and returns a bounded heating command through the shared plant interface. The feedback connection works mechanically and the implementation checks pass. It has not established a meaningful control-performance advantage.

In the first test round it beats the PI reference on tracking RMSE in 20/40 settings, with a median RMSE ratio of 1.000058. In a second, explicitly exploratory round comparing tracking and command variation, it beats a matched simple-filter controller on tracking in 23/40 settings, with a median RMSE ratio of 0.999249, about 0.075% improvement. It is no worse on both tracking and command variation in only 15/40 settings.

Do not promote either configuration as a validated improvement for tokamaks. Retain the adapter as an experimental, functioning controller candidate and preserve the conventional controls.

## What this implements, and what it does not

This is NEW controller development. It borrows the 12-layer, nine-position complementary pair topology, including the middle self-pair. It uses measurement filters instead of the original HTML's synthetic representation functions. It does not execute the original fractal carriers, complex aggregation, score reward or network links, and it does not implement a preprint transform. These results cannot be attributed to the complete original engine or assumed to describe the filed invention.

The measurement path is:

`noisy energy sample -> filter bank -> delayed-error pair selection -> energy estimate -> tracking error -> feedforward + PI -> shared command limiter -> delayed actuator -> independent energy plant`

The controlled state comes from the plant's power-balance integration. It is never overwritten with an internal score or centered artificially on the reference.

## Candidate equations and interface

The controller is sampled every 0.02 s. Each layer l has filter time constants:

`tau[l,i] = scale × (1 + 0.12 l) × [0, .01, .02, .04, .08, .16, .32, .64, 1.28][i] seconds`

For tau > 0, `alpha = 1 − exp(−0.02/tau)`; tau = 0 copies the current measurement. The filters follow `bank += alpha × (measurement − bank)`.

Before updating the bank, each candidate's risk incorporates squared error between its previous value and the arriving measurement, with exponential memory time 0.25 s. A slot switches to its complementary partner only if that partner's estimated risk is less than 0.98 times the current choice's risk. This estimates measurement-prediction quality, not physical stability or an optimal control cost.

The selected values are averaged across layers and slots. The estimate is `(1−blend) × measurement + blend × selected_average`. The control error is `reference − estimate`. The raw command is `2 × reference + Kp × error + integral`, in the illustrative model's MW units. Conditional integration prevents accumulation further into a command/slew limit. The shared plant code imposes identical amplitude, slew, delay and actuator-lag constraints for every controller.

Only the measured sample, current reference, previous controller state and limited-command feedback are used. The adapter does not receive the true noise-free energy, future disturbances or test-only confinement parameters.

## Plant and evidence boundary

The unchanged reduced plant is `dW/dt = P − W/tau_E + d`, with a first-order delayed heating actuator. W is MJ, P is MW and time is seconds. The parameters remain illustrative, not fitted to EAST, ITER or another machine. The source energy-balance reference and model omissions were established in the preceding baseline package; the published energy balance is equation (14) of [Boyer and Schuster, 2015](https://www6.lehigh.edu/~eus204/per/publications/journals/nf15a_burnisotopicfuel.pdf). This experiment does not reproduce that paper's full burn model.

The only plant-code change in this round permits a controller factory to instantiate the new controller through the existing measurement/command boundary. Integration, references, noise generation and limits remain the same. Exact reproduction of the legacy PI reference through this interface was verified.

## First round: tracking-focused selection

Development uses the same four baseline development conditions, separately from the new test noise seeds. Both families search Kp in {2,5,10} and Ki in {0,0.5,2,5}. The simple exponential filter searches eight time constants from 0 to 0.32 s, giving 96 configurations. The paired controller searches three time scales and two blend values, giving 72 configurations. All choices use mean development RMSE only. Search budgets are similar but not identical, and neither search establishes an optimum.

Selected simple filter: Kp=5, Ki=0.5, tau=0. Selected paired controller: Kp=5, Ki=0.5, scale=0.25, blend=0.25. The simple family therefore selected the ordinary PI reference in this round.

Eight test conditions cover nominal response, confinement change, additional heat loss, longer delay, slower actuator, limited power, increased sensor noise, and combined noise/delay. Five new seeds per condition produce 40 settings. Seven controller variants produce 280 runs. These are constructed cases, not independent tokamak discharges.

| Paired controller compared with | Lower RMSE / 40 | Median paired RMSE ratio |
|---|---:|---:|
| Prior P reference | 12 | 1.006061 |
| Prior PI reference / tuned simple filter | 20 | 1.000058 |
| Same paired controller with switching disabled | 38 | 0.994147 |
| Same paired controller with one layer | 27 | 0.999797 |

Switching helps this specific multiscale-filter construction compared with its no-switch ablation, but that does not translate into superiority over conventional PI. The one-layer difference is tiny. The ablations hold selected gains/time scale/blend fixed rather than retuning each reduced model, so they are mechanism checks, not comparisons against optimally tuned simpler models.

The paired method reduces command variation against PI by a median 1.582 MW of accumulated command changes over the six-second run. Command variation is not energy consumption, actuator wear measured on hardware or a physical efficiency result.

## Second round: matched tracking/command tradeoff

After the first results, an exploratory objective was defined: among configurations within 1% of the best simple family's development RMSE, choose the one with lowest mean development command variation. The 1% budget is an analyst-selected diagnostic tolerance, not a tokamak requirement. This objective was applied equally to both families using development data only.

Selected simple filter: Kp=5, Ki=2, tau=0.02 s. Selected paired filter: Kp=5, Ki=2, scale=0.25, blend=1. Five fresh noise seeds were evaluated on the same eight scenario families, giving 160 additional runs for four methods. Fresh seeds do not constitute independent physical validation or wholly new scenario validation.

Against the simple-filter controller, the paired candidate has:

- Lower tracking RMSE in 23/40 settings.
- Less command variation in 26/40.
- No worse results on both measures in 15/40.
- Median tracking RMSE ratio 0.999249 and median command-variation difference −0.4403 MW.

Against the unsmoothed PI reference, it reduces command variation in all 40 settings, but improves tracking in only 13/40. Median RMSE is about 1.08% higher. The reduction in command activity comes with a tracking tradeoff; it is not an unqualified improvement.

## Verification and decision

All 440 final evaluation runs have finite outputs and satisfy the common command limits and slew restrictions. RMSE and command-variation metrics were independently recomputed from every saved trace, totaling 880 checked metrics. This count excludes development tuning runs and does not mean 880 independent experiments.

For the primary paired configuration, future-disturbance changes leave prior outputs unchanged; raising the initial measured energy lowers the requested heating command; and halving the plant integration step while preserving controller sampling changes sampled W by at most 2.23e-15 MJ in the checked case. These finite tests establish implementation consistency, not a general stability proof.

The engineering outcome is a functioning experimental measurement-to-actuator connection. The scientific outcome is no demonstrated meaningful advantage over the tested conventional alternatives. Further work should specify an application-derived tracking/actuator objective and validate the plant scenario before broadening claims. Adding more layers or highlighting tiny RMSE wins is not justified by these results.

## Reproduction

Python with NumPy is required. Run:

```
python run.py
python audit.py
python tradeoff.py
python audit_tradeoff.py
```

The package includes complete controller and plant source, development selections, all test traces and metrics, both rounds' summaries, verification and hashes. The original source files were not edited.
