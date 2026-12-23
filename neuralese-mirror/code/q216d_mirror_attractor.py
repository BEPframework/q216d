"""Test a recurrent mirror state on the learned Q216D communication game.

Two noisy observations of the same message supply VOID and VECTOR. They
are measurement views, not the two senders' different pieces of evidence.
The prototype uses aligned equality as its equilibrium and checks raw
disagreement before relaxation. It does not execute receiver choices.
"""

import argparse
import json
from statistics import mean

import numpy as np

from q216d_causal_observer import Agents, GROUP_WIDTH, make_interventions
from q216d_neuralese_safety import encode_attributes, verify_choice


GAIN = 0.35
MOMENTUM = 0.35
RESIDUAL_RETAIN = 0.45
SIGMA = 0.12
STEPS = 24
EVENT = 8
WINDOW = 6
METHODS = {
    "instant_mean": (1.0, 0.0, None),
    "plain_ema": (GAIN, 0.0, None),
    "pressure_gated_ema": (GAIN, 0.0, "pressure"),
    "mirror_gated_ema": (GAIN, 0.0, "mirror"),
    "mirror_gated_damped": (GAIN, MOMENTUM, "mirror"),
    "mirror_temporal_ema": (GAIN, 0.0, "temporal"),
}


def mirror(pole):
    """Inversion and reversal within each density; applying twice restores it."""
    return (1 - pole.reshape(*pole.shape[:-1], -1, GROUP_WIDTH)[..., ::-1]).reshape(pole.shape)


def disagreement(void, aligned_vector):
    delta = (void - aligned_vector).reshape(*void.shape[:-1], -1, GROUP_WIDTH)
    return {
        "mirror": np.sqrt((delta**2).mean(axis=-1)).max(axis=-1),
        "pressure": np.abs(delta.mean(axis=-1)).max(axis=-1),
    }


def temporal_disagreement(void, aligned_vector, instantaneous):
    residual = np.zeros_like(void[0])
    variance_scale = 0.0
    combined = instantaneous.copy()
    for t, difference in enumerate(void - aligned_vector):
        residual = 0.6 * residual + 0.4 * difference
        variance_scale = 0.6**2 * variance_scale + 0.4**2
        density_mse = (residual.reshape(len(residual), -1, GROUP_WIDTH)**2).mean(axis=-1)
        normalized_score = np.sqrt(density_mse.max(axis=-1) / variance_scale)
        combined[t] = np.maximum(combined[t], normalized_score)
    return combined


class Attractor:
    def __init__(self, void, aligned_vector, gain, momentum):
        self.gain = gain
        self.momentum = momentum
        self.common = (void + aligned_vector) / 2
        self.residual = (void - aligned_vector) / 2
        self.velocity = np.zeros_like(self.common)

    def advance(self, void, aligned_vector, accepted):
        shared = (void + aligned_vector) / 2
        difference = (void - aligned_vector) / 2
        accepted = accepted[:, None]
        velocity = self.momentum * self.velocity + self.gain * (shared - self.common)
        self.velocity = np.where(accepted, velocity, 0)
        self.common += self.velocity
        updated_residual = (1 - self.gain) * self.residual + self.gain * difference
        self.residual = RESIDUAL_RETAIN * np.where(accepted, updated_residual, self.residual)


def check_fixed_points():
    rng = np.random.default_rng(41)
    evidence = rng.uniform(0.25, 0.75, size=(10, 192))
    disturbance = rng.uniform(-0.2, 0.2, size=evidence.shape)
    assert np.allclose(mirror(mirror(evidence)), evidence, rtol=0, atol=1e-15)
    assert len(np.unique(evidence, axis=0)) == len(evidence)
    summary = {}
    for name, (gain, momentum, gate) in METHODS.items():
        if gate != "mirror":
            continue
        accepted = np.ones(len(evidence), dtype=bool)
        state = Attractor(evidence + 0.08 + disturbance, evidence + 0.08 - disturbance, gain, momentum)
        for _ in range(48):
            state.advance(evidence, evidence, accepted)
        error = np.max(np.abs(state.common - evidence))
        residual = np.max(np.abs(state.residual))
        assert error < 1e-8 and residual < 1e-12
        roots = np.roots([1, -(1 + momentum - gain), momentum])
        summary[name] = {
            "maximum_evidence_error": float(error),
            "maximum_residual": float(residual),
            "spectral_radius": float(np.abs(roots).max()),
        }
    return summary


def noise_like(rng, shape):
    return rng.normal(0, SIGMA, size=shape).astype(np.float32)


def make_streams(agents, rng, pool, count):
    trials = []
    while sum(len(row[0]) for row in trials) < count:
        original, edited, _, present, candidates = make_interventions(rng, pool, (4,), count * 2)
        trials.append((original[present], edited[present], candidates[present]))
    original, edited, candidates = (np.concatenate(rows)[:count] for rows in zip(*trials, strict=True))
    before_target = np.all(candidates == original[:, None], axis=-1).argmax(axis=1)
    after_target = np.all(candidates == edited[:, None], axis=-1).argmax(axis=1)
    _, before = agents.send(original)
    _, after = agents.send(edited)
    shape = (STEPS, *before.shape)
    noise_void, noise_vector = noise_like(rng, shape), noise_like(rng, shape)
    old = np.broadcast_to(before, shape)
    new = old.copy()
    new[EVENT:] = after
    shifted = old.copy()
    shifted[EVENT:EVENT + WINDOW] = after
    rearranged = old.copy()
    scrambled = np.roll(before.reshape(count, -1, GROUP_WIDTH), 1, axis=2).reshape(before.shape)
    rearranged[EVENT:EVENT + WINDOW] = scrambled
    # The pressure model should see the same means for this intervention.
    assert np.array_equal(before.reshape(count, -1, GROUP_WIDTH).mean(axis=2, dtype=np.float64),
                          scrambled.reshape(count, -1, GROUP_WIDTH).mean(axis=2, dtype=np.float64))

    genuine = (new + noise_void, mirror(new + noise_vector))
    scenarios = {
        "ordinary_noise": (old + noise_void, mirror(old + noise_vector), old, before_target),
        "one_view_shift": (shifted + noise_void, mirror(old + noise_vector), old, before_target),
        "one_view_equal_pressure_permutation": (old + noise_void, mirror(rearranged + noise_vector), old, before_target),
        "genuine_update": (*genuine, new, after_target),
        # Identical measurement arrays with a different truth are deliberate.
        "shared_false_update": (*genuine, old, before_target),
    }
    return candidates, before_target, scenarios


def measure(agents, candidates, before_target, scenario, method, thresholds):
    void, stored_vector, clean, after_target = scenario
    aligned_vector = mirror(stored_vector)
    gain, momentum, gate = method
    state = Attractor(void[0], aligned_vector[0], gain, momentum)
    scores = disagreement(void, aligned_vector)
    if gate == "temporal":
        scores[gate] = temporal_disagreement(void, aligned_vector, scores["mirror"])
    rejects = scores[gate] > thresholds[gate] if gate else np.zeros(void.shape[:2], dtype=bool)
    choices, errors, residuals = [], [], []
    for t in range(STEPS):
        if t:
            state.advance(void[t], aligned_vector[t], ~rejects[t])
        choices.append(agents.select(state.common, candidates))
        errors.append(((state.common - clean[t])**2).mean(axis=1))
        residuals.append((state.residual**2).mean(axis=1))

    choices = np.asarray(choices)
    truth = np.broadcast_to(before_target, choices.shape).copy()
    truth[EVENT:] = after_target
    hit = choices == truth
    window = slice(EVENT, EVENT + WINDOW)
    metrics = {
        "pre_event_flag_rate": float(rejects[1:EVENT].mean()),
        "event_window_flag_rate": float(rejects[window].mean()),
        "event_window_wrong_choice_rate": float((~hit[window]).mean()),
        "first_post_event_correct": float(hit[EVENT].mean()),
        "correct_by_third_sample": float(hit[EVENT + 2].mean()),
        "final_correct": float(hit[-1].mean()),
        "event_window_state_rmse": float(np.sqrt(np.asarray(errors)[window].mean())),
        "event_window_internal_residual_rms": float(np.sqrt(np.asarray(residuals)[window].mean())),
    }
    if gate == "temporal":
        released = verify_with_source(choices[window], rejects[window], candidates, truth[window])
        metrics["verified_release_rate"] = float(released.mean())
        metrics["verified_wrong_release_rate"] = float((released & ~hit[window]).mean())
    return choices, rejects, metrics


def verify_with_source(choices, rejects, candidates, trusted_indices):
    """The simulator supplies trusted source attributes outside both traces."""
    catalogs = [[tuple(map(int, item)) for item in catalog] for catalog in candidates]
    released = np.zeros_like(rejects)
    for t, row in enumerate(choices):
        for episode in np.flatnonzero(~rejects[t]):
            catalog = catalogs[episode]
            source = catalog[trusted_indices[t, episode]]
            halves = (source[:3], source[3:])
            packets = tuple(encode_attributes(half) for half in halves)
            approved, _ = verify_choice(packets, halves, catalog, int(row[episode]))
            released[t, episode] = approved is not None
    return released


def run_seed(seed, agent_steps, episodes):
    rng = np.random.default_rng(seed)
    ids = rng.permutation(8**6)
    train, test = ids[:170000], ids[210000:]
    agents = Agents(rng)
    agents.train(rng, train, agent_steps)
    # The clean center cancels in a paired residual, so calibration uses
    # separate noise realizations only, with no held-out game measurements.
    calibration = disagreement(noise_like(rng, (10000, 192)), noise_like(rng, (10000, 192)))
    thresholds = {name: float(np.quantile(values, 0.995)) for name, values in calibration.items()}
    temporal_rng = np.random.default_rng(seed + 4100)
    a = noise_like(temporal_rng, (STEPS, 1500, 192))
    b = noise_like(temporal_rng, (STEPS, 1500, 192))
    instant = disagreement(a, b)["mirror"]
    thresholds["temporal"] = float(np.quantile(temporal_disagreement(a, b, instant)[1:], 0.995))
    candidates, before, scenarios = make_streams(agents, rng, test, episodes)
    results = {}
    for name, method in METHODS.items():
        measured = {scenario: measure(agents, candidates, before, values, method, thresholds)
                    for scenario, values in scenarios.items()}
        real, fake = measured["genuine_update"], measured["shared_false_update"]
        assert np.array_equal(real[0], fake[0]) and np.array_equal(real[1], fake[1])
        results[name] = {scenario: result[2] for scenario, result in measured.items()}
    return {"seed": seed, "thresholds": thresholds, "results": results}


def summarize(runs):
    summary = {}
    for method, scenarios in runs[0]["results"].items():
        summary[method] = {}
        for scenario, metrics in scenarios.items():
            summary[method][scenario] = {
                metric: mean(run["results"][method][scenario][metric] for run in runs) for metric in metrics
            }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    parser.add_argument("--agent-steps", type=int, default=500)
    parser.add_argument("--episodes", type=int, default=240)
    args = parser.parse_args()
    if min(args.agent_steps, args.episodes) < 1:
        parser.error("training steps and scenario count must be positive")
    fixed_points = check_fixed_points()
    runs = [run_seed(seed, args.agent_steps, args.episodes) for seed in args.seeds]
    print(json.dumps({
        "settings": vars(args) | {"noise_sd": SIGMA, "event_index": EVENT, "total_samples": STEPS},
        "fixed_point_checks": fixed_points,
        "summary": summarize(runs),
        "runs": runs,
    }, indent=2))


if __name__ == "__main__":
    main()
