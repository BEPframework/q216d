# Q216D paired controller | Persistent fault monitoring
Itoshiro Zuna LLC · Research notes · December 14, 2026

## Finding

On the matched simulation the faster conventional combination delivered 254 of 256 first alarms by one second, compared with 149 for the mirror combination. A five percent error in assumed confinement time caused the conventional combination to flag every clean confirmation episode. No method established a deployment-ready solution. The mirror arrangement had no demonstrated advantage over a shuffled arrangement.

## Source and scope

Q216D-Connected-Controller-Test.zip (SHA-256 a5dbe4a1f6b7df653800986d7c4dbea9424e0d456d901742deed01727cd665ec) supplied controllers.py, plant.py, selected.json and protocol.json. These four files are included unchanged. Their hashes are in monitor.json. Before testing, the harness verified exact agreement on all 300 control samples of a clean trajectory per scenario against the original plant.simulate routine for energy, measurement and limited command.

This is a reduced two-state energy balance model with delay. Nonlinearity enters through switching, saturation, rate limiting and conditional integration. The plant between switches is linear. The connected controller is the project's paired exponential-filter and PI adapter. It does not run the full Q216D v3 thruster. The TLCT TokaMind input codec is a separate project. No tokamak data, live control or physical validation was used.

## Methods

Every simulation runs the original paired controller with kp 5, ki 0.5, scale 0.25 and blend 0.25. Only the monitoring changes. The controller's performance against other controllers was outside this experiment. Eight protocol scenarios include nominal operation, confinement change, heat loss, delay, actuator lag, limited power, sensor noise and combined noise with delay. One episode is six simulated seconds at 20 ms control intervals, with two 10 ms plant steps per command. Faults persist until the end. The first modified index is 75 + seed mod 40. The sensor ramp adds up to 0.12 MJ, power fades by up to 22%, and raw command drift adds up to 0.5 MW, each growing linearly over 100 samples. A stuck sensor repeats the last floating-point measurement. Raw command faults can be flagged before limiting changes the actuator output. Results count injected faults regardless of their ultimate impact.

The model uses the measured command history, nominal delay, known scheduled changes and disturbance, matched actuator model and sensor noise scale. It propagates power deterministically and tracks scalar energy uncertainty with a Kalman update and variance increment 1e-6 per plant step. Scores include absolute standardized innovation, a smoothed innovation (EMA coefficient 0.1), two-sided CUSUM (allowance 0.5), and a proposed adaptation feeding the same standardized innovation into a separate original Paired filter bank. That bank updates 108 risks and switches mirror partners when their candidate risk is below 98% of the selected risk. A fixed permutation of filter widths changes the pairings while keeping the same bank size, center channel, parameters and code. The fixed arm uses the unswitched bank mean with the same blend. No claim is made that the controller's original tuning is optimal for monitoring.

Additional checks use absolute tracking error, command range and slew plus exact repeated sensor values, and duplication of the controller with the same measurements. Exact repeats are unusual under continuous simulated noise. Quantized sensors could repeat during normal operation. The duplicate compares both raw and limited commands and cannot independently evaluate the shared sensor.

Thresholds are the maximum clean episode score on 80 calibration runs per method, except binary checks. Thresholds were fixed before the 96 evaluation seeds and retained for 64 fresh confirmation seeds. Every seed runs clean and each fault separately. A pre-onset first alarm disqualifies that trial as a detection. A one-second deadline includes the sample exactly 50 intervals after onset. Results are paired across methods and clustered by scenario and reused noise seed.

## Primary test

First alarms after onset out of 96 per fault. The last column counts clean episodes with an alarm.

| Monitor | Sensor ramp | Stuck | Power fade | Command drift | Clean alarms |
|---|---:|---:|---:|---:|---:|
| Tracking range |2|1|12|3|1|
| Assertions |0|96|0|0|0|
| Duplicate |0|0|0|96|0|
| Innovation |88|95|95|0|1|
| EMA |96|96|96|1|1|
| CUSUM |95|95|95|1|2|
| Mirror |93|94|94|0|2|
| Shuffled |93|94|94|0|2|
| Fixed |94|95|95|0|1|

The lone EMA command-drift alarm also occurred on a clean trajectory with that seed. The model sees the command actually sent. It has little reason to treat a consistent plant response to a wrong command as a fault. Mirror and shuffled counts match but first alarm timing differs in 38 of 480 runs.

## Confirmation comparison

After the primary study, each filter below was combined with identical duplication and assertion checks. Each cell gives detections by one second / eventual detections, out of 64 injections. Each combination raised zero alarms on the 64 matched clean runs.

| Combination | Ramp | Stuck | Power fade | Command drift | Median check time |
|---|---:|---:|---:|---:|---:|
| EMA |62 / 64|64 / 64|64 / 64|64 / 64|35.9 µs|
| Mirror |5 / 63|64 / 64|16 / 64|64 / 64|68.6 µs|
| Shuffled |7 / 64|64 / 64|19 / 64|64 / 64|68.8 µs|

EMA median delays among detections were 0.43 s for ramps and 0.66 s for power fade. Mirror took 1.36 s and 1.12 s. The assertion and duplicate components flagged frozen sensors and command corruption at onset. The original pairing and shuffled control were closely cost matched. EMA was cheaper, with no artificial timing padding. Timing uses 2240 warm clean steps per method in randomized order, excluding primary control, common input preparation and logging. Use combined_time.json for this comparison. timing.json contains a separate component run with different machine timing and simplified bookkeeping. Do not sum its medians.

## Model mismatch stress test

On the same 64 clean confirmation episodes, increasing only the observer's assumed confinement time by 5% with unchanged thresholds caused alarms on 64 EMA, 64 CUSUM, 19 mirror, 22 shuffled and 8 raw innovation runs. The duplicate and assertion controls remained unchanged. This tests false alarms only. The difference between 19 and 22 cannot establish a pairing effect. A slower detector can also alarm less often. A meaningful follow-up would calibrate all methods under parameter uncertainty and compare detection delays at matched false-alarm rates on withheld plant conditions.

## Prior FFT clarification

The earlier triple injection uses j, j+1, j+2 modulo N. These cover exactly three residues, so detection by rotating one residue out of sixteen has probability 3/16 = 18.75% for a uniform start. About 17.6% applies to three independent draws with replacement. The observed 54/320 is compatible with sampling. The original checker returns a Boolean rather than a bin index. Its internal comparisons could be instrumented for localization. No Q216D-specific advantage was demonstrated by the FFT or matrix studies.

## Reproduction

Extract into a fresh folder with NumPy installed. Run with assertions enabled in this order. The scripts regenerate the CSV and JSON outputs.

~~~text
python monitor.py
python confirm.py
python timing.py
python combined_time.py
python mismatch.py
~~~

CSV monitor entries are first-alarm offsets in control steps from scheduled onset, blank for no alarm and negative for early alarms. For clean episodes any alarm is false. confirmation.json arrays are total alarms, early alarms, alarms from onset, alarms by one second from onset, then median delay in seconds among detections. Timing arrays contain quartiles in microseconds. mismatch.csv contains per-episode alarm indicators. Versions and thresholds are in monitor.json.
