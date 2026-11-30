"""Eval metrics, written by hand (no sklearn) so the maths is visible."""


def accuracy(expected: list, predicted: list) -> float:
    """Share of items where prediction == expected."""
    if not expected:
        return 0.0
    return sum(e == p for e, p in zip(expected, predicted, strict=True)) / len(expected)


def confusion(expected: list[bool], predicted: list[bool]) -> dict[str, int]:
    """Counts for a yes/no label. 'Positive' means True (e.g. vulnerable / escalate)."""
    pairs = list(zip(expected, predicted, strict=True))
    return {
        "tp": sum(e and p for e, p in pairs),  # really yes, said yes
        "fn": sum(e and not p for e, p in pairs),  # really yes, said NO  <- the dangerous one
        "fp": sum(not e and p for e, p in pairs),  # really no, said yes (false alarm)
        "tn": sum(not e and not p for e, p in pairs),
    }


def recall(expected: list[bool], predicted: list[bool]) -> float:
    """Of all the real positives, how many did we catch?  tp / (tp + fn)."""
    c = confusion(expected, predicted)
    return c["tp"] / (c["tp"] + c["fn"]) if (c["tp"] + c["fn"]) else 1.0


def precision(expected: list[bool], predicted: list[bool]) -> float:
    """Of everything we flagged, how many were real?  tp / (tp + fp)."""
    c = confusion(expected, predicted)
    return c["tp"] / (c["tp"] + c["fp"]) if (c["tp"] + c["fp"]) else 1.0


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0
