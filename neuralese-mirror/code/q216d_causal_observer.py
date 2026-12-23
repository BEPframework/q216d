"""Train a three-agent vector game and test a learned Q216D observer.

Run with Python and NumPy. The script uses synthetic objects, trains locally,
and prints JSON. Observation and confirmation are separate: a probe proposes
an attribute, and replay must confirm that reverting it restores the choice.
"""

import argparse
import json
from statistics import mean

import numpy as np


POLE = 96
GROUPS = 24
GROUP_WIDTH = 8
ATTRIBUTES = 6
CANDIDATES = 20
SHIFTS = np.arange(ATTRIBUTES - 1, -1, -1) * 3
ATTR_OFFSETS = np.arange(ATTRIBUTES) * 8
NEIGHBOR_ATTRS = np.repeat(np.arange(ATTRIBUTES), 7)
NEIGHBOR_EDITS = np.tile(np.arange(1, 8), ATTRIBUTES)


def attributes(ids):
    return (ids[:, None] >> SHIFTS) & 7


def neighbors(objects):
    result = np.repeat(objects[:, None, :], 42, axis=1)
    result[:, np.arange(42), NEIGHBOR_ATTRS] += NEIGHBOR_EDITS
    result %= 8
    return result


def initialize(rng, inputs, outputs):
    return rng.normal(0, 1 / np.sqrt(inputs), (inputs, outputs)).astype(np.float32)


class Adam:
    def __init__(self, parameters, rate):
        self.parameters = parameters
        self.rate = rate
        self.first = [np.zeros_like(p) for p in parameters]
        self.second = [np.zeros_like(p) for p in parameters]
        self.steps = 0

    def step(self, gradients):
        self.steps += 1
        for p, g, first, second in zip(self.parameters, gradients, self.first, self.second, strict=True):
            first *= 0.9
            first += 0.1 * g
            second *= 0.999
            second += 0.001 * g**2
            first_corrected = first / (1 - 0.9**self.steps)
            second_corrected = second / (1 - 0.999**self.steps)
            p -= self.rate * first_corrected / (np.sqrt(second_corrected) + 1e-8)


def loss_gradient(scores, targets):
    exp = np.exp(scores - scores.max(axis=1, keepdims=True))
    probabilities = exp / exp.sum(axis=1, keepdims=True)
    probabilities[np.arange(len(targets)), targets] -= 1
    return probabilities / len(targets)


class Agents:
    def __init__(self, rng, slots=None):
        self.a = initialize(rng, 24, POLE)
        self.b = initialize(rng, 24, POLE)
        self.receiver = initialize(rng, POLE * 2, 64)
        self.actions = initialize(rng, 64, 48)
        self.slots = slots
        self.optimizer = Adam([self.a, self.b, self.receiver, self.actions], 0.007)

    def send(self, objects):
        one_hot = np.eye(8, dtype=np.float32)[objects].reshape(-1, 48)
        raw_a = one_hot[:, :24] @ self.a
        raw_b = one_hot[:, 24:] @ self.b
        signal = 1 / (1 + np.exp(-np.clip(np.concatenate((raw_a, raw_b), axis=1), -20, 20)))
        return one_hot, signal

    def receive(self, message, candidates):
        hidden = np.maximum((message - 0.5) @ self.receiver, 0)
        scores_by_attribute = hidden @ self.actions
        columns = candidates + ATTR_OFFSETS
        scores = scores_by_attribute[np.arange(len(message))[:, None, None], columns].sum(axis=2)
        return scores, hidden, columns

    def select(self, message, candidates):
        return self.receive(message, candidates)[0].argmax(axis=1)

    def train(self, rng, pool, steps, edit_rng=None):
        for _ in range(steps):
            objects = attributes(rng.choice(pool, size=128))
            alternatives = neighbors(objects)
            order = rng.random((len(objects), 42)).argsort(axis=1)[:, : CANDIDATES - 1]
            rivals = alternatives[np.arange(len(objects))[:, None], order]
            candidates = np.concatenate((objects[:, None], rivals), axis=1)
            permutation = rng.random((len(objects), CANDIDATES)).argsort(axis=1)
            candidates = candidates[np.arange(len(objects))[:, None], permutation]
            targets = (permutation == 0).argmax(axis=1)

            inputs, clean = self.send(objects)
            message = clean + rng.normal(0, 0.12, clean.shape).astype(np.float32)
            scores, hidden, columns = self.receive(message, candidates)
            delta = loss_gradient(scores, targets)
            score_grad = np.zeros((len(objects), 48), dtype=np.float32)
            np.add.at(score_grad, (np.arange(len(objects))[:, None, None], columns), delta[:, :, None])
            hidden_grad = (score_grad @ self.actions.T) * (hidden > 0)
            sender_grad = (hidden_grad @ self.receiver.T) * clean * (1 - clean)
            grad_a = inputs[:, :24].T @ sender_grad[:, :POLE]
            grad_b = inputs[:, 24:].T @ sender_grad[:, POLE:]
            if self.slots is not None:
                extra_a, extra_b = self.localization_gradient(edit_rng, objects, inputs, clean)
                grad_a += extra_a
                grad_b += extra_b
            self.optimizer.step([
                grad_a,
                grad_b,
                (message - 0.5).T @ hidden_grad,
                hidden.T @ score_grad,
            ])

    def localization_gradient(self, rng, objects, inputs, clean):
        """Penalize message changes outside the edited attribute's slot."""
        edited = objects.copy()
        rows = np.arange(len(objects))
        attr = rng.integers(ATTRIBUTES, size=len(objects))
        edited[rows, attr] = (edited[rows, attr] + rng.choice((1, 2, 3, 5, 6, 7), len(objects))) % 8
        edited_inputs, edited_signal = self.send(edited)
        outside = self.slots != attr[:, None]
        # Gradient of 0.25 * mean(sum(outside_slot_delta ** 2)).
        error = 0.5 / len(objects) * (edited_signal - clean) * outside
        before_grad = -error * clean * (1 - clean)
        after_grad = error * edited_signal * (1 - edited_signal)
        grad_a = inputs[:, :24].T @ before_grad[:, :POLE] + edited_inputs[:, :24].T @ after_grad[:, :POLE]
        grad_b = inputs[:, 24:].T @ before_grad[:, POLE:] + edited_inputs[:, 24:].T @ after_grad[:, POLE:]
        return grad_a, grad_b


def make_interventions(rng, pool, edits, count):
    records = []
    while sum(len(record) for record in records) < count:
        base = rng.choice(pool, size=count * 2)
        which = rng.integers(ATTRIBUTES, size=len(base))
        change = rng.choice(edits, size=len(base))
        original = attributes(base)
        value = original[np.arange(len(base)), which]
        edited_id = base + (((value + change) % 8 - value) << SHIFTS[which])
        keep = np.isin(edited_id, pool)
        records.append(np.stack((base[keep], edited_id[keep], which[keep], change[keep]), axis=1))

    base, edited_id, which, change = np.concatenate(records)[:count].T
    original, edited = attributes(base), attributes(edited_id)
    alt = neighbors(original)
    edited_neighbor = which * 7 + change - 1
    random_order = rng.random((count, 42))
    rows = np.arange(count)
    random_order[rows, edited_neighbor] = 2
    indices = random_order.argsort(axis=1)[:, : CANDIDATES - 1]
    # Sometimes the changed object is absent. A latent edit alone cannot
    # settle whether the receiver's choice changed.
    present = rng.random(count) < 0.75
    indices[present, -1] = edited_neighbor[present]
    candidates = np.concatenate((original[:, None], alt[rows[:, None], indices]), axis=1)
    order = rng.random((count, CANDIDATES)).argsort(axis=1)
    return original, edited, which, present, candidates[rows[:, None], order]


def make_double_interventions(rng, pool, count):
    records = []
    while sum(len(record) for record in records) < count:
        base = rng.choice(pool, size=count * 16)
        first = rng.integers(ATTRIBUTES, size=len(base))
        second = (first + rng.integers(1, ATTRIBUTES, size=len(base))) % ATTRIBUTES
        # Adding 4 modulo 8 toggles the high bit of one attribute.
        only_first = base ^ (4 << SHIFTS[first])
        only_second = base ^ (4 << SHIFTS[second])
        both = only_first ^ (4 << SHIFTS[second])
        keep = np.isin(only_first, pool) & np.isin(only_second, pool) & np.isin(both, pool)
        records.append(np.stack((base[keep], only_first[keep], only_second[keep], both[keep],
                                 first[keep], second[keep]), axis=1))
    base, only_first, only_second, both, first, second = np.concatenate(records)[:count].T
    states = [attributes(ids) for ids in (base, only_first, only_second, both)]
    order = rng.random((count, 42))
    rows = np.arange(count)
    order[rows, first * 7 + 3] = 2
    order[rows, second * 7 + 3] = 2
    alternatives = neighbors(states[0])[rows[:, None], order.argsort(axis=1)[:, : CANDIDATES - 4]]
    candidates = np.concatenate((np.stack(states, axis=1), alternatives), axis=1)
    permutation = rng.random((count, CANDIDATES)).argsort(axis=1)
    return states, first, second, candidates[rows[:, None], permutation]


def record_interventions(agents, trials):
    original, edited, which, present, candidates = trials
    _, before = agents.send(original)
    _, after = agents.send(edited)
    choice_before = agents.select(before, candidates)
    choice_after = agents.select(after, candidates)
    # VECTOR is stored inverted and mirrored within each density. Undo the
    # mapping before comparing the same coordinate across the two frames.
    def rocket(message):
        a, b = np.split(message, 2, axis=1)
        vector = 1 - b.reshape(-1, 12, GROUP_WIDTH)[..., ::-1]
        return np.concatenate((a, vector.reshape(-1, POLE)), axis=1)

    delta = (rocket(after) - rocket(before)).reshape(-1, GROUPS, GROUP_WIDTH)
    delta[:, 12:] = -delta[:, 12:, ::-1].copy()
    rows = np.arange(len(before))
    return {
        "delta": delta.reshape(-1, POLE * 2) * 4,
        "labels": which,
        "changed": choice_before != choice_after,
        "choices_before": choice_before,
        "before": original,
        "after": edited,
        "candidates": candidates,
        "receiver_base_accuracy": float(np.mean(np.all(candidates[rows, choice_before] == original, axis=1))),
        "receiver_edited_accuracy_when_present": float(np.mean(np.all(
            candidates[rows[present], choice_after[present]] == edited[present], axis=1
        ))),
    }


class Observer:
    def __init__(self, rng, kind, order):
        self.kind = kind
        self.order = order
        self.dense = kind.startswith("plain_dense")
        self.signed = kind.endswith("signed")
        self.head = initialize(rng, GROUPS, ATTRIBUTES)
        self.bias = np.zeros(ATTRIBUTES, dtype=np.float32)
        if self.dense:
            self.pool = initialize(rng, POLE * 2, GROUPS)
        else:
            self.pool = np.full((GROUPS, GROUP_WIDTH), 1 / GROUP_WIDTH, dtype=np.float32)
        params = [self.head, self.bias]
        if kind != "fixed_pressure":
            params.append(self.pool)
        self.optimizer = Adam(params, 0.008)

    def forward(self, delta):
        if self.kind == "fixed_pressure":
            features = delta.reshape(-1, GROUPS, GROUP_WIDTH)
            pooled = np.abs(features.mean(axis=2))
        elif self.dense:
            features = delta if self.signed else np.abs(delta)
            pooled = features @ self.pool
        else:
            features = delta[:, self.order].reshape(-1, GROUPS, GROUP_WIDTH)
            if not self.signed:
                # An edit and its inverse should identify the same attribute.
                features = np.abs(features)
            pooled = (features * self.pool).sum(axis=2)
        scores = pooled @ self.head + self.bias
        return scores, pooled, features

    def train(self, rng, delta, labels, steps):
        for _ in range(steps):
            rows = rng.integers(len(labels), size=128)
            scores, pooled, features = self.forward(delta[rows])
            grad = loss_gradient(scores, labels[rows])
            gradients = [pooled.T @ grad, grad.sum(axis=0)]
            pool_grad = grad @ self.head.T
            if self.dense:
                gradients.append(features.T @ pool_grad)
            elif self.kind != "fixed_pressure":
                gradients.append((features * pool_grad[:, :, None]).sum(axis=0))
            self.optimizer.step(gradients)


def evaluate(agents, observer, recorded):
    scores, _, _ = observer.forward(recorded["delta"])
    changed = recorded["changed"]
    if not changed.any():
        raise RuntimeError("No choice-changing interventions to evaluate")
    proposed = scores[changed].argmax(axis=1)
    labels = recorded["labels"][changed]

    # Undo only the proposed attribute and replay the actual receiver.
    # A wrong proposal leaves the edited observation as it was.
    reverted = recorded["after"][changed].copy()
    rows = np.arange(len(reverted))
    reverted[rows, proposed] = recorded["before"][changed][rows, proposed]
    _, message = agents.send(reverted)
    confirmed = agents.select(message, recorded["candidates"][changed]) == recorded["choices_before"][changed]
    correct = proposed == labels
    if not np.array_equal(confirmed, correct):
        raise RuntimeError("Replay result disagreed with the one-attribute intervention")
    return {
        "interventions": len(changed),
        "changed_choices": int(changed.sum()),
        "unchanged_choices": int((~changed).sum()),
        "attribution_accuracy_on_changed_choices": float(correct.mean()),
        "replay_confirmed": int(confirmed.sum()),
        "replay_rejected": int((~confirmed).sum()),
        "incorrect_published": int((confirmed & ~correct).sum()),
    }


def evaluate_slots(agents, slots, trials):
    """Check whether swapping a latent slot transfers the decision both ways."""
    original, edited, which, present, candidates = trials
    _, before = agents.send(original)
    _, after = agents.send(edited)
    choice_before = agents.select(before, candidates)
    choice_after = agents.select(after, candidates)
    changed = choice_before != choice_after
    if not changed.any():
        raise RuntimeError("No choice changes to audit for this slot model")

    before_changed, after_changed = before[changed], after[changed]
    candidates_changed = candidates[changed]
    from_choice, to_choice = choice_before[changed], choice_after[changed]
    true_attr = which[changed]
    delta = np.abs(after_changed - before_changed)
    slot_magnitudes = np.stack([delta[:, slots == attr].sum(axis=1) for attr in range(ATTRIBUTES)], axis=1)
    proposed = slot_magnitudes.argmax(axis=1)
    use_after = slots == proposed[:, None]
    forward = agents.select(np.where(use_after, after_changed, before_changed), candidates_changed)
    backward = agents.select(np.where(use_after, before_changed, after_changed), candidates_changed)
    confirmed = (forward == to_choice) & (backward == from_choice)
    correct = proposed == true_attr

    unintended = np.zeros(len(true_attr), dtype=bool)
    for attr in range(ATTRIBUTES):
        patched = np.where(slots == attr, after_changed, before_changed)
        prediction = agents.select(patched, candidates_changed)
        unintended |= (attr != true_attr) & (prediction != from_choice)

    rows = np.arange(len(original))
    return {
        "trials": len(original),
        "changed_choices": int(changed.sum()),
        "receiver_base_accuracy": float(np.mean(np.all(candidates[rows, choice_before] == original, axis=1))),
        "receiver_edited_accuracy_when_present": float(np.mean(np.all(
            candidates[rows[present], choice_after[present]] == edited[present], axis=1
        ))),
        "slot_attribution_accuracy": float(np.mean(correct)),
        "correct_and_confirmed": int((correct & confirmed).sum()),
        "incorrect_but_confirmed": int((~correct & confirmed).sum()),
        "published_coverage": float(confirmed.mean()),
        "any_other_slot_changed_choice": float(unintended.mean()),
    }


def evaluate_double_slots(agents, slots, trials):
    states, first, second, candidates = trials
    messages = [agents.send(objects)[1] for objects in states]
    observed = [agents.select(message, candidates) for message in messages]
    base, _, _, both = messages
    use_first = slots == first[:, None]
    use_second = slots == second[:, None]
    transferred = [agents.select(np.where(mask, both, base), candidates)
                   for mask in (use_first, use_second, use_first | use_second)]
    correct_choices = [np.all(candidates[np.arange(len(first)), choice] == state, axis=1)
                       for choice, state in zip(observed, states, strict=True)]
    all_correct = np.logical_and.reduce(correct_choices)
    all_transferred = np.logical_and.reduce([actual == expected
                                             for actual, expected in zip(transferred, observed[1:], strict=True)])
    return {
        "trials": len(first),
        "all_four_receiver_choices_correct": int(all_correct.sum()),
        "both_individual_swaps_and_combined_swap_match_actual_choices": int(all_transferred.sum()),
        "correct_receiver_and_faithful_swaps": int((all_correct & all_transferred).sum()),
    }


def run_seed(seed, agent_steps, observer_steps, calibration_size, test_size):
    rng = np.random.default_rng(seed)
    ids = rng.permutation(8**ATTRIBUTES)
    agent_pool, calibration_pool, test_pool = np.split(ids, [170000, 210000])
    agents = Agents(rng)
    agents.train(rng, agent_pool, agent_steps)

    seen_edits, unseen_edits = (1, 2, 3, 5, 6, 7), (4,)
    calibration = record_interventions(agents, make_interventions(rng, calibration_pool, seen_edits, calibration_size))
    trials = {
        "heldout_objects": make_interventions(rng, test_pool, seen_edits, test_size),
        "heldout_objects_and_edit": make_interventions(rng, test_pool, unseen_edits, test_size),
    }
    test = {name: record_interventions(agents, cases) for name, cases in trials.items()}
    order = np.arange(POLE * 2)
    shuffled = np.concatenate((rng.permutation(POLE), POLE + rng.permutation(POLE)))
    channels = {
        "fixed_pressure": order,
        "q216d_learned_signed": order,
        "q216d_learned_groups": order,
        "plain_learned_groups": shuffled,
        "plain_dense_24": order,
    }
    output = {}
    keep = calibration["changed"]
    if not keep.any():
        raise RuntimeError("No choice-changing interventions to train on")
    for kind, permutation in channels.items():
        observer_rng = np.random.default_rng(seed + 500)
        observer = Observer(observer_rng, kind, permutation)
        observer.train(observer_rng, calibration["delta"][keep], calibration["labels"][keep], observer_steps)
        output[kind] = {name: evaluate(agents, observer, recorded) for name, recorded in test.items()}

    canonical_slots = np.repeat(np.arange(ATTRIBUTES), POLE * 2 // ATTRIBUTES)
    matched_slots = canonical_slots[shuffled]
    slot_trials = trials["heldout_objects_and_edit"]
    double_trials = make_double_interventions(rng, test_pool, min(1000, test_size))
    slot_results = {"untrained_slots": evaluate_slots(agents, canonical_slots, slot_trials)}
    double_results = {"untrained_slots": evaluate_double_slots(agents, canonical_slots, double_trials)}
    for label, slots in (("q216d_trained_slots", canonical_slots), ("plain_trained_slots", matched_slots)):
        model_rng = np.random.default_rng(seed + 800)
        trained = Agents(model_rng, slots)
        trained.train(model_rng, agent_pool, agent_steps, np.random.default_rng(seed + 900))
        slot_results[label] = evaluate_slots(trained, slots, slot_trials)
        double_results[label] = evaluate_double_slots(trained, slots, double_trials)

    return {
        "seed": seed,
        "calibration_choice_changes": int(keep.sum()),
        "receiver": {name: {key: data[key] for key in data if key.startswith("receiver_")}
                     for name, data in test.items()},
        "observers": output,
        "slot_training": slot_results,
        "two_attribute_stress_test": double_results,
    }


def summarize(runs):
    endpoint = "heldout_objects_and_edit"
    metric = "attribution_accuracy_on_changed_choices"
    names = runs[0]["observers"]
    result = {}
    for name in names:
        scores = [run["observers"][name][endpoint][metric] for run in runs]
        result[name] = {"mean_accuracy": mean(scores), "per_seed": scores}
    q_scores = result["q216d_learned_groups"]["per_seed"]
    comparisons = {}
    for control in ("plain_learned_groups", "plain_dense_24"):
        gaps = [q - plain for q, plain in zip(q_scores, result[control]["per_seed"], strict=True)]
        comparisons[control] = {"mean_gain": mean(gaps), "seed_wins": sum(gap > 0 for gap in gaps)}
    slots = {}
    double = {}
    for name in runs[0]["slot_training"]:
        rows = [run["slot_training"][name] for run in runs]
        slots[name] = {
            "mean_slot_attribution_accuracy": mean(row["slot_attribution_accuracy"] for row in rows),
            "mean_receiver_edited_accuracy_when_present": mean(row["receiver_edited_accuracy_when_present"] for row in rows),
            "changed_choices": sum(row["changed_choices"] for row in rows),
            "correct_and_confirmed": sum(row["correct_and_confirmed"] for row in rows),
            "incorrect_but_confirmed": sum(row["incorrect_but_confirmed"] for row in rows),
            "mean_published_coverage": mean(row["published_coverage"] for row in rows),
            "mean_any_other_slot_changed_choice": mean(row["any_other_slot_changed_choice"] for row in rows),
        }
        double_rows = [run["two_attribute_stress_test"][name] for run in runs]
        double[name] = {metric: sum(row[metric] for row in double_rows) for metric in double_rows[0]}
    return {
        "primary_endpoint": endpoint,
        "attribution": result,
        "q216d_vs_controls": comparisons,
        "q216d_layout_benefit": len(runs) == 5 and all(
            comparison["mean_gain"] >= 0.01 and comparison["seed_wins"] >= 4
            for comparison in comparisons.values()
        ),
        "slot_training": slots,
        "two_attribute_stress_test": double,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    parser.add_argument("--agent-steps", type=int, default=1000)
    parser.add_argument("--observer-steps", type=int, default=650)
    parser.add_argument("--calibration-size", type=int, default=5000)
    parser.add_argument("--test-size", type=int, default=2500)
    args = parser.parse_args()
    if min(args.agent_steps, args.observer_steps, args.calibration_size, args.test_size) < 1:
        parser.error("step counts and sample sizes must be positive")
    runs = [run_seed(seed, args.agent_steps, args.observer_steps, args.calibration_size, args.test_size)
            for seed in args.seeds]
    print(json.dumps({"settings": vars(args), "summary": summarize(runs), "runs": runs}, indent=2))


if __name__ == "__main__":
    main()
