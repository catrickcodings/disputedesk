from evals.metrics import accuracy, confusion, precision, recall

EXP = [True, True, True, False, False]
PRED = [True, True, False, True, False]  # caught 2 of 3, one false alarm


def test_confusion_counts():
    assert confusion(EXP, PRED) == {"tp": 2, "fn": 1, "fp": 1, "tn": 1}


def test_recall_and_precision():
    assert recall(EXP, PRED) == 2 / 3
    assert precision(EXP, PRED) == 2 / 3


def test_always_yes_gets_perfect_recall_but_poor_precision():
    """Why we report both: flagging everyone 'catches' everyone."""
    always = [True] * 5
    assert recall(EXP, always) == 1.0 and precision(EXP, always) == 3 / 5


def test_accuracy():
    assert accuracy(["a", "b", "c"], ["a", "x", "c"]) == 2 / 3
