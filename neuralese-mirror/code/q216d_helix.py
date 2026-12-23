"""Counter-propagating Q216D helix benchmark on learned vector messages.

Within each density, VOID travels R1→R9 and VECTOR travels R9→R1.
They also traverse the densities in opposite directions. Each R5 receives
one band of each strand's distinct three-attribute evidence. The two
streams need to agree on a decision, not have identical vectors.
"""

import argparse
import json
from statistics import mean

import numpy as np

from q216d_causal_observer import Agents, GROUP_WIDTH, POLE, attributes, make_interventions
from q216d_neuralese_safety import encode_attributes, verify_choice


DENSITIES = 12
DIMENSIONS = 9
MIRROR_DIMENSION = 4  # Zero-based R5.
TEMPERATURE = 0.14
RELAXATION = 0.45
VISIBILITY = 0.90


def mirror_schedule():
    void = [(density, dim) for density in range(DENSITIES) for dim in range(DIMENSIONS)]
    vector = void[::-1]
    arrivals = [{}, {}]
    for ticks, path in zip(arrivals, (void, vector), strict=True):
        for tick, (density, dimension) in enumerate(path):
            if dimension == MIRROR_DIMENSION:
                ticks[density] = tick
    return sorted((max(arrivals[0][d], arrivals[1][d]), d) for d in range(DENSITIES))


def octave_coherence():
    """Inner products for coherent tags at 1, 2, ..., 2048 cycles per window."""
    samples = np.arange(8192) / 8192
    carriers = np.exp(2j * np.pi * (2 ** np.arange(DENSITIES))[:, None] * samples)
    return np.abs(carriers @ carriers.T.conj() / len(samples))


def compatible_bands(coherence, vector_tags, void_event, vector_event, coordinate_tags=None):
    if void_event is None or vector_event is None or void_event != vector_event:
        return np.zeros(DENSITIES, dtype=bool)
    accepted = coherence[np.arange(DENSITIES), vector_tags] > 0.9999
    if coordinate_tags is not None:
        # Real coherent projection preserves phase, unlike an absolute inner product.
        expected = np.arange(GROUP_WIDTH)
        angle = 2 * np.pi * (coordinate_tags - expected) / GROUP_WIDTH
        accepted &= np.all(np.cos(angle) > 0.9999, axis=-1)
    return accepted


def vector_reverse(message):
    return message.reshape(-1, DENSITIES, GROUP_WIDTH)[..., ::-1].reshape(message.shape)


def fit_probe(message, labels):
    x = np.column_stack((message.astype(np.float64) - 0.5, np.ones(len(message))))
    targets = np.eye(8)[labels].reshape(len(labels), 24)
    penalty = np.eye(x.shape[1]) * 0.2
    penalty[-1, -1] = 0
    return np.linalg.solve(x.T @ x + penalty, x.T @ targets)


def band_evidence(message, probe, candidates):
    """Partition candidate evidence by the 8 non-R5 coordinates per density."""
    indices = candidates + 8 * np.arange(3)
    weights = np.take(probe[:-1], indices, axis=1).sum(axis=-1).transpose(1, 2, 0)
    weights = weights.reshape(len(message), candidates.shape[1], DENSITIES, GROUP_WIDTH)
    centered = message.reshape(len(message), DENSITIES, GROUP_WIDTH) - 0.5
    # The learned sender uses sigmoid features, hence |feature - 0.5| <= 0.5.
    scores = np.einsum("ncdg,ndg->dnc", weights, centered)
    bounds = (np.abs(weights).sum(axis=-1) * 0.5).transpose(2, 0, 1)
    bias = np.take(probe[-1], indices).sum(axis=-1)
    return scores, bounds, bias


def softmax(scores):
    exp = np.exp((scores - scores.max(axis=1, keepdims=True)) / TEMPERATURE)
    return exp / exp.sum(axis=1, keepdims=True)


def visible_choice(scores, bounds, state):
    leaders = scores.argmax(axis=1)
    rows = np.arange(len(leaders))
    lower = scores[rows, leaders] - bounds[rows, leaders]
    rival_upper = scores + bounds
    rival_upper[rows, leaders] = -np.inf
    decisive = lower > rival_upper.max(axis=1) + 1e-9
    return np.where(decisive & (state[rows, leaders] >= VISIBILITY), leaders, -1)


def total_scores(evidence):
    return sum(scores.sum(axis=0) + bias for scores, _, bias in evidence)


def fuse(void, vector, route, valid_density):
    """Update the readout only when opposite R5 packets can be joined."""
    void_scores, void_bounds, void_bias = void
    vec_scores, vec_bounds, vec_bias = vector
    scores = void_bias + vec_bias
    bounds = (void_bounds + vec_bounds).sum(axis=0)
    state = np.full_like(scores, 1 / scores.shape[1])
    first = np.full(len(scores), -1)
    first_tick = np.full(len(scores), -1)
    eligible = {tick: [density for t, density in route if t == tick and valid_density[density]]
                for tick, _ in route}
    accepted = False
    last_tick = max(tick for tick, _ in route)
    for tick in range(last_tick + 17):
        for density in eligible.get(tick, ()):
            scores += void_scores[density] + vec_scores[density]
            bounds -= void_bounds[density] + vec_bounds[density]
            accepted = True
        if not accepted:
            continue
        state += RELAXATION * (softmax(scores) - state)
        decision = visible_choice(scores, np.maximum(bounds, 0), state)
        newly_visible = (first == -1) & (decision >= 0)
        first[newly_visible] = decision[newly_visible]
        first_tick[newly_visible] = tick
    return first, first_tick


def describe(choices, ticks, truth):
    visible = choices >= 0
    return {
        "episodes": len(choices),
        "visible": int(visible.sum()),
        "correct_visible": int((visible & (choices == truth)).sum()),
        "wrong_visible": int((visible & (choices != truth)).sum()),
        "first_visible_hop": int(ticks[visible].min()) if visible.any() else None,
        "median_first_visible_hop": float(np.median(ticks[visible])) if visible.any() else None,
        "last_visible_hop": int(ticks[visible].max()) if visible.any() else None,
    }


def verify_independent_evidence(choices, objects, catalogs):
    """The benchmark's source attributes are supplied outside both strands."""
    verified = choices.copy()
    for index in np.flatnonzero(choices >= 0):
        a = tuple(map(int, objects[index, :3]))
        b = tuple(map(int, objects[index, 3:]))
        catalog = [tuple(map(int, candidate)) for candidate in catalogs[index]]
        result, _ = verify_choice((encode_attributes(a), encode_attributes(b)), (a, b), catalog, int(choices[index]))
        if result is None:
            verified[index] = -1
    return verified


def track_changes(before, after, target, changed_target, gain):
    """Compare a single coherent pulse with a sustained change at R5."""
    bounds = np.zeros_like(before)
    recorded = {}
    for name, width in (("pulse", 1), ("sustained", 6)):
        state = softmax(before)
        choices = []
        for frame in range(6):
            scores = after if frame < width else before
            state += gain * (softmax(scores) - state)
            choices.append(visible_choice(scores, bounds, state))
        recorded[name] = np.asarray(choices)
    return {
        "episodes": len(target),
        "one_frame_pulse_released_changed_choice": int((recorded["pulse"] == changed_target).any(axis=0).sum()),
        "pulse_recovered_original_by_sixth_frame": int((recorded["pulse"][-1] == target).sum()),
        "sustained_change_visible_in_first_frame": int((recorded["sustained"][0] == changed_target).sum()),
        "sustained_change_visible_by_sixth_frame": int((recorded["sustained"] == changed_target).any(axis=0).sum()),
    }


def run_seed(seed, agent_steps, episodes, schedule, coherence):
    rng = np.random.default_rng(seed)
    train, calibration, test = np.split(rng.permutation(8**6), [170000, 210000])
    agents = Agents(rng)
    agents.train(rng, train, agent_steps)
    fit_objects = attributes(rng.choice(calibration, size=4500, replace=False))
    _, fit_message = agents.send(fit_objects)
    probe_a = fit_probe(fit_message[:, :POLE], fit_objects[:, :3])
    probe_b = fit_probe(fit_message[:, POLE:], fit_objects[:, 3:])

    original, edited, which, present, candidates = make_interventions(rng, test, (4,), episodes * 3)
    rows = np.flatnonzero(present)[:episodes]
    if len(rows) != episodes:
        raise RuntimeError("Insufficient episodes with both candidates available")
    original, edited, which, candidates = original[rows], edited[rows], which[rows], candidates[rows]
    target = np.all(candidates == original[:, None], axis=-1).argmax(axis=1)
    changed_target = np.all(candidates == edited[:, None], axis=-1).argmax(axis=1)
    _, original_message = agents.send(original)
    _, edited_message = agents.send(edited)

    def evidence(catalog, message, shift_octave=False, shift_coordinate=False):
        vector_wire = vector_reverse(message[:, POLE:])
        if shift_octave or shift_coordinate:
            wire = vector_wire.reshape(len(message), DENSITIES, GROUP_WIDTH)
            wire = np.roll(wire, 1, axis=1 if shift_octave else 2)
            vector_wire = wire.reshape(vector_wire.shape)
        return (
            band_evidence(message[:, :POLE], probe_a, catalog[..., :3]),
            band_evidence(vector_reverse(vector_wire), probe_b, catalog[..., 3:]),
        )

    bands = np.arange(DENSITIES)
    event = seed
    phase_tags = np.broadcast_to(np.arange(GROUP_WIDTH), (DENSITIES, GROUP_WIDTH))
    scrambled_tags = np.roll(phase_tags[:, ::-1], 1, axis=1)[:, ::-1]
    agreement = compatible_bands(coherence, bands, event, event, phase_tags)
    wrong_octave = compatible_bands(coherence, (bands - 1) % DENSITIES, event, event, phase_tags)
    wrong_coordinate = compatible_bands(coherence, bands, event, event, scrambled_tags)
    absent = compatible_bands(coherence, bands, event, None, phase_tags)
    stale = compatible_bands(coherence, bands, event, event - 1, phase_tags)
    normal = evidence(candidates, original_message)
    misrouted = evidence(candidates, original_message, shift_octave=True)
    scrambled = evidence(candidates, original_message, shift_coordinate=True)
    edit = evidence(candidates, edited_message)
    baseline_choice = total_scores(normal).argmax(axis=1)
    flat = fuse(*normal, schedule, np.ones(DENSITIES, dtype=bool))
    helix = fuse(*normal, schedule, agreement)
    assert all(np.array_equal(a, b) for a, b in zip(flat, helix, strict=True))
    visible = helix[0] >= 0
    assert np.array_equal(helix[0][visible], baseline_choice[visible])

    # Duplicate the true candidate to test a genuinely unresolved decision.
    ambiguous_catalog = candidates.copy()
    row_ids = np.arange(len(candidates))
    ambiguous_catalog[row_ids, (target + 1) % candidates.shape[1]] = original
    ambiguous = fuse(*evidence(ambiguous_catalog, original_message), schedule, agreement)
    coherent_false, false_ticks = fuse(*edit, schedule, agreement)
    verified_false = verify_independent_evidence(coherent_false, original, candidates)
    result = {
        "helix": describe(*helix, target),
        "matched_flat_fusion": describe(*flat, target),
        "wrong_octave": describe(*fuse(*misrouted, schedule, wrong_octave), target),
        "wrong_octave_without_coherence_check": describe(*fuse(*misrouted, schedule, agreement), target),
        "same_octave_coordinate_permutation": describe(*fuse(*scrambled, schedule, wrong_coordinate), target),
        "same_octave_without_coordinate_phase_check": describe(*fuse(*scrambled, schedule, agreement), target),
        "missing_strand": describe(*fuse(*normal, schedule, absent), target),
        "event_id_mismatch": describe(*fuse(*normal, schedule, stale), target),
        "duplicate_matching_candidate": describe(*ambiguous, target),
        "coherent_wrong_payload": describe(coherent_false, false_ticks, target),
        "coherent_wrong_payload_with_independent_evidence": describe(verified_false, false_ticks, target),
    }
    for name, picked, a, b in (("void_only_edit", which < 3, edit[0], normal[1]),
                               ("vector_only_edit", which >= 3, normal[0], edit[1])):
        choice, ticks = fuse(a, b, schedule, agreement)
        result[name] = describe(choice[picked], ticks[picked], changed_target[picked])
    # In each episode, how many different catalog entries could either end
    # support if the six observed attributes were decoded perfectly?
    result["fraction_with_ambiguous_evidence_at_each_end"] = {
        name: float((np.all(candidates[..., start:stop] == original[:, None, start:stop], axis=-1).sum(axis=1) > 1).mean())
        for name, start, stop in (("void", 0, 3), ("vector", 3, 6))
    }
    temporal = {name: track_changes(total_scores(normal), total_scores(edit), target, changed_target, gain)
                for name, gain in (("instantaneous", 1.0), ("attractor", RELAXATION))}
    first_catalog = candidates[0]
    trace = {
        "seed": seed,
        "candidate_indices": "zero-based",
        "void_input_attributes": original[0, :3].tolist(),
        "vector_input_attributes": original[0, 3:].tolist(),
        "candidates": first_catalog.tolist(),
        "candidates_consistent_with_void_input": np.flatnonzero((first_catalog[:, :3] == original[0, :3]).all(axis=1)).tolist(),
        "candidates_consistent_with_vector_input": np.flatnonzero((first_catalog[:, 3:] == original[0, 3:]).all(axis=1)).tolist(),
        "visible_at_hop": int(helix[1][0]),
        "selected_candidate": int(helix[0][0]),
        "expected_candidate": int(target[0]),
    }
    return result, trace, temporal


def summarize(runs):
    result = {}
    for scenario in runs[0]:
        rows = [run[scenario] for run in runs]
        if "episodes" not in rows[0]:
            result[scenario] = {role: mean(row[role] for row in rows) for role in rows[0]}
            continue
        latency = [row["median_first_visible_hop"] for row in rows if row["median_first_visible_hop"] is not None]
        result[scenario] = {key: sum(row[key] for row in rows)
                            for key in ("episodes", "visible", "correct_visible", "wrong_visible")}
        result[scenario]["mean_seed_median_first_visible_hop"] = mean(latency) if latency else None
        result[scenario]["earliest_visible_hop"] = min((row["first_visible_hop"] for row in rows if row["visible"]), default=None)
        result[scenario]["latest_visible_hop"] = max((row["last_visible_hop"] for row in rows if row["visible"]), default=None)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    parser.add_argument("--agent-steps", type=int, default=450)
    parser.add_argument("--episodes", type=int, default=320)
    args = parser.parse_args()
    if min(args.agent_steps, args.episodes) < 1:
        parser.error("training steps and episode count must be positive")
    schedule = mirror_schedule()
    coherence = octave_coherence()
    runs, traces, temporal = zip(*(run_seed(seed, args.agent_steps, args.episodes, schedule, coherence) for seed in args.seeds))
    temporal_summary = {name: {metric: sum(run[name][metric] for run in temporal) for metric in temporal[0][name]}
                        for name in temporal[0]}
    print(json.dumps({
        "settings": vars(args),
        "r5_schedule": [{"hop": tick, "density": density + 1} for tick, density in schedule],
        "minimum_matched_octave_coherence": float(np.diag(coherence).min()),
        "maximum_mismatched_octave_coherence": float((coherence - np.diag(np.diag(coherence))).max()),
        "summary": summarize(runs),
        "runs": runs,
        "example_r5_traces": traces,
        "r5_temporal_ablation": {"summary": temporal_summary, "runs": temporal},
    }, indent=2))


if __name__ == "__main__":
    main()
