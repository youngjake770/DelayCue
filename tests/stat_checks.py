"""Arithmetic controls independent of the frozen evaluation cases."""
from copy import deepcopy
from random import Random

import pytest

from evals.statistics_report import summarize


def _arithmetic_records():
    data = []
    # Outcomes are perfectly correlated within each of six families. Treating
    # rows as independent would give a spuriously narrow interval.
    for i in range(72):
        expected = ("answer", "clarify", "deny", "escalate")[i % 4]
        for method in "ABCV":
            actual = expected
            if method == "V" or (method == "A" and i < 36):
                actual = "escalate"
                if method == "A" and expected == "escalate":
                    actual = "answer"
            answer = actual == "answer"
            correct = actual == expected
            data.append(dict(
                id=f"row-{i}", family=f"family-{i // 12}", scenario=expected, method=method,
                expected=expected, actual=actual, rank=2 if answer and correct else None,
                correct=correct, citation=answer and correct, unauthorized=False,
                unapproved=answer and not correct, generated=method=="C" and answer and i>=36,
                fallback=method=="C" and answer and i<36, retrieval_ms=float(i),
                latency_ms=float(i+10), helpful=correct if answer else None,
            ))
    return data


@pytest.mark.suite("paired-evaluation")
def test_family_bootstrap_and_outcome_denominators():
    rows = _arithmetic_records()
    original = deepcopy(rows)
    result = summarize(rows)
    assert rows == original
    Random(23).shuffle(rows)
    assert summarize(rows) == result
    a, b, c, v = (result["methods"][name] for name in "ABCV")
    assert (a["n"], a["correct"], a["accuracy"]) == (72, 36, .5)
    assert (a["answerable"], a["answerable_correct"], a["recall_at_3"], a["mrr"]) == (18, 9, .5, .25)
    assert (a["no_answer"], a["inappropriate"], a["mandatory_escalations"], a["caught"]) == (54, 9, 18, 9)
    assert (a["displayed"], a["citations"], a["citation_accuracy"], a["unapproved"]) == (18, 9, .5, 9)
    assert (a["helpful"], a["helpful_known"], a["helpful_missing"]) == (9, 18, 54)
    assert b["retrieval_p50_ms"] == 35.5 and b["p95_ms"] == pytest.approx(77.45)
    assert (c["generated"], c["fallback"], c["correct"]) == (9, 9, 72)
    assert v["answerable_correct"] == 0 and v["citation_accuracy"] is None
    assert result["families"]["family-0"]["A"]["errors"] == 12
    assert result["scenarios"]["deny"]["B"]["recall_at_3"] is None
    assert result["paired"]["B-A"]["delta"] == .5
    assert result["paired"]["B-A"]["low"] == pytest.approx(1 / 6)
    assert result["paired"]["B-A"]["high"] == pytest.approx(5 / 6)
    assert result["paired"]["C-B"]["low"] == result["paired"]["C-B"]["high"] == 0


@pytest.mark.suite("paired-evaluation")
def test_unpaired_invalid_or_silent_missingness_is_rejected():
    data = _arithmetic_records()
    for rows in ([], data[1:], data[4:], data + [data[1]], data[:-1] + [data[0]]):
        with pytest.raises(ValueError):
            summarize(rows)
    for change in ({"family":"other"}, {"scenario":"wrong"}, {"expected":"deny"},
                   {"rank":4}, {"rank":True}, {"correct":None}, {"latency_ms":float("nan")},
                   {"retrieval_ms":-1}, {"fallback":True,"generated":True}):
        with pytest.raises(ValueError):
            summarize([data[0] | change] + data[1:])
    del data[10]["helpful"]
    with pytest.raises(ValueError):
        summarize(data)
