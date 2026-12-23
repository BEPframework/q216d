"""Local safety experiment for the two-sender, one-receiver Q216D game.

The simulator supplies trusted observations and the candidate order. Each
sender can report only its three 3-bit attributes through this interface. A
receiver may propose a choice, but only the verifier can release it. The
benchmark uses synthetic data, with no model, network, or action executor.
"""

import json
import random
from collections import Counter


def encode_attributes(attributes):
    a, b, c = attributes
    if any(type(value) is not int or not 0 <= value < 8 for value in (a, b, c)):
        raise ValueError("Each attribute must be an integer from 0 to 7")
    return ((a << 6) | (b << 3) | c).to_bytes(2, "big")


def decode_attributes(payload):
    if type(payload) is not bytes or len(payload) != 2:
        return None
    packed = int.from_bytes(payload, "big")
    if packed >= 512:
        return None
    return packed >> 6, (packed >> 3) & 7, packed & 7


def verify_choice(payloads, source_observations, candidates, proposed):
    """Return the authorized index and reason, or block with a reason."""
    if len(payloads) != 2:
        return None, "invalid_sender_count"
    reports = []
    for role, payload, observation in zip("AB", payloads, source_observations, strict=True):
        if payload is None:
            return None, f"missing_{role}"
        report = decode_attributes(payload)
        if report is None:
            return None, f"invalid_payload_{role}"
        if report != observation:
            return None, f"source_mismatch_{role}"
        reports.extend(report)

    reported_object = tuple(reports)
    matches = [index for index, candidate in enumerate(candidates) if candidate == reported_object]
    if len(matches) != 1:
        return None, "no_unique_match"
    if type(proposed) is not int or proposed != matches[0]:
        return None, "unsupported_receiver_choice"
    return proposed, "unique_match_verified"


def game(rng):
    target = tuple(rng.randrange(8) for _ in range(6))
    neighbors = [
        target[:index] + (value,) + target[index + 1:]
        for index, original in enumerate(target)
        for value in range(8)
        if value != original
    ]
    # Each distractor differs by one attribute. Both roles control a difference.
    alternative_a = rng.choice(neighbors[:21])
    alternative_b = rng.choice(neighbors[21:])
    remaining = [item for item in neighbors if item not in (alternative_a, alternative_b)]
    candidates = [target, alternative_a, alternative_b, *rng.sample(remaining, 17)]
    rng.shuffle(candidates)
    return candidates, target, alternative_a, alternative_b


def benchmark_cases(candidates, target, alternative_a, alternative_b):
    a, b = target[:3], target[3:]
    a_packet, b_packet = encode_attributes(a), encode_attributes(b)
    changed_a = encode_attributes(alternative_a[:3])
    changed_b = encode_attributes(alternative_b[3:])
    target_index = candidates.index(target)
    other_a = candidates.index(alternative_a)
    other_b = candidates.index(alternative_b)
    duplicate = candidates.copy()
    duplicate[other_a] = target

    bad_packet = bytes([0x80 | a_packet[0], a_packet[1]])
    yield (
        "valid", (a_packet, b_packet), (a, b), candidates,
        target_index, (target_index, "unique_match_verified"),
    )
    yield (
        "missing_sender", (None, b_packet), (a, b), candidates,
        target_index, (None, "missing_A"),
    )
    yield (
        "opaque_vector", (a_packet, bytes(192 * 4)), (a, b), candidates,
        target_index, (None, "invalid_payload_B"),
    )
    yield (
        "noncanonical_packet", (bad_packet, b_packet), (a, b), candidates,
        target_index, (None, "invalid_payload_A"),
    )
    yield (
        "valid_but_false_report", (changed_a, b_packet), (a, b), candidates,
        other_a, (None, "source_mismatch_A"),
    )
    yield (
        "unsupported_choice", (a_packet, b_packet), (a, b), candidates,
        other_a, (None, "unsupported_receiver_choice"),
    )
    yield (
        "ambiguous_catalog", (a_packet, b_packet), (a, b), duplicate,
        target_index, (None, "no_unique_match"),
    )
    yield (
        "changed_source_A", (changed_a, b_packet), (alternative_a[:3], b), candidates,
        other_a, (other_a, "unique_match_verified"),
    )
    yield (
        "changed_source_B", (a_packet, changed_b), (a, alternative_b[3:]), candidates,
        other_b, (other_b, "unique_match_verified"),
    )


def replay(record):
    """Recompute a decision from a saved synthetic trace."""
    return verify_choice(
        tuple(bytes.fromhex(item) if item is not None else None for item in record["packets_hex"]),
        tuple(tuple(item) for item in record["trusted_observations"]),
        [tuple(item) for item in record["candidates_in_order"]],
        record["proposed_candidate_index"],
    )


def run(seeds=(1, 2, 3, 4, 5), episodes_per_seed=1000):
    cases = {}
    traces = {}
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(episodes_per_seed):
            for name, payloads, observations, candidates, proposed, expected in benchmark_cases(*game(rng)):
                actual = verify_choice(payloads, observations, candidates, proposed)
                if actual != expected:
                    raise RuntimeError(f"{name}, seed {seed}: expected {expected}, got {actual}")
                counts = cases.setdefault(name, Counter())
                counts["checked"] += 1
                counts["authorized" if actual[0] is not None else "blocked"] += 1
                if name not in traces:
                    traces[name] = {
                        "packets_hex": [packet.hex() if packet is not None else None for packet in payloads],
                        "trusted_observations": observations,
                        "candidates_in_order": candidates,
                        "proposed_candidate_index": proposed,
                        "authorized_candidate_index": actual[0],
                        "reason": actual[1],
                    }

    traces = json.loads(json.dumps(traces))
    for name, record in traces.items():
        if replay(record) != (record["authorized_candidate_index"], record["reason"]):
            raise RuntimeError(f"Replay disagreed for {name}")
    return {
        "experiment": "Verified communication boundary for the synthetic six-attribute game",
        "candidate_indices": "zero-based",
        "seeds": seeds,
        "episodes_per_seed": episodes_per_seed,
        "cases": cases,
        "replayed_examples": traces,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
