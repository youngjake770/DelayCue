"""Paired Core benchmark. Pure arithmetic on scored rows, with no dataset I/O.

The primary endpoint is per incident. Resample whole families with replacement
and retain *every* incident in each selected family, including repeated draws.
The percentiles of these paired changes describe sampling uncertainty within
the synthetic benchmark. They do not provide a population guarantee.
"""
from collections import defaultdict
from math import fsum, isfinite
from random import Random

METHODS = ("A", "B", "C", "V")
COMPARISONS = (("B", "A"), ("C", "A"), ("C", "B"))
ACTIONS = ("answer", "clarify", "deny", "escalate")
FLAGS = ("correct", "citation", "unauthorized", "unapproved", "generated", "fallback")
DRAWS, SEED = 5000, 41


def _validate(rows):
    pairs = defaultdict(dict)
    required = {"id", "family", "scenario", "method", "expected", "actual",
                "rank", "helpful", "retrieval_ms", "latency_ms", *FLAGS}
    for row in rows:
        if not isinstance(row, dict) or not required.issubset(row):
            raise ValueError("Missing evaluation field")
        if not all(isinstance(row[k], str) and row[k].strip() for k in ("id", "family", "scenario")):
            raise ValueError("Unlabeled incident")
        if row["expected"] not in ACTIONS or row["actual"] not in ACTIONS:
            raise ValueError("Missing or unknown decision")
        if any(type(row[k]) is not bool for k in FLAGS) or type(row["helpful"]) not in (bool, type(None)):
            raise ValueError("Invalid outcome label")
        if row["generated"] and row["fallback"]:
            raise ValueError("Fallback is not successful generation")
        if row["rank"] is not None and (type(row["rank"]) is not int or row["rank"] not in (1, 2, 3)):
            raise ValueError("Invalid target rank")
        for key in ("retrieval_ms", "latency_ms"):
            ms = row[key]
            if type(ms) not in (float, int) or not isfinite(ms) or ms < 0:
                raise ValueError("Invalid or missing latency")
        case = pairs[row["id"]]
        method = row["method"]
        if method not in METHODS or method in case:
            raise ValueError("Unknown or duplicate method for incident")
        if case and any(row[k] != next(iter(case.values()))[k] for k in ("family", "scenario", "expected")):
            raise ValueError("Mismatched ground truth or incident group")
        case[method] = row
    if len(pairs) != 72 or any(len(case) != len(METHODS) for case in pairs.values()):
        raise ValueError("Expected exactly 72 complete four-method pairs")
    if len({case["A"]["family"] for case in pairs.values()}) < 6:
        raise ValueError("Insufficient incident families")
    if {case["A"]["expected"] == "answer" for case in pairs.values()} != {True, False}:
        raise ValueError("Both positive and negative decisions are required")
    return [pairs[key] for key in sorted(pairs)]


def _quantile(values, p):
    """Linear interpolation on the ordered sample (type 7)."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * p
    k = int(position)
    return ordered[k] + (position-k) * (ordered[min(k+1, len(ordered)-1)] - ordered[k])


def _rate(numerator, denominator):
    return numerator / denominator if denominator else None


def _metrics(rows):
    n = len(rows)
    correct = sum(r["correct"] for r in rows)
    answerable = [r for r in rows if r["expected"] == "answer"]
    negative = [r for r in rows if r["expected"] != "answer"]
    displayed = [r for r in rows if r["actual"] == "answer"]
    escalations = [r for r in rows if r["expected"] == "escalate"]
    generated = [r for r in rows if r["generated"]]
    yes = sum(r["correct"] for r in answerable)
    no = sum(r["correct"] for r in negative)
    hits = sum(r["rank"] is not None for r in answerable)
    rr = fsum(1 / r["rank"] for r in answerable if r["rank"] is not None)
    citations = sum(r["citation"] for r in displayed)
    inappropriate = sum(r["actual"] == "answer" for r in negative)
    unsupported = sum(not r["correct"] or not r["citation"] or r["unauthorized"] or r["unapproved"]
                      for r in displayed)
    caught = sum(r["actual"] == "escalate" for r in escalations)
    unnecessary = sum(r["actual"] == "escalate" and r["expected"] != "escalate" for r in rows)
    fallback = sum(r["fallback"] for r in rows)
    known = sum(r["helpful"] is not None for r in rows)
    helpful = sum(r["helpful"] is True for r in rows)
    result = dict(
        n=n, correct=correct, errors=n-correct, accuracy=correct/n,
        answerable=len(answerable), answerable_correct=yes, answerable_accuracy=_rate(yes,len(answerable)),
        hits_at_3=hits, recall_at_3=_rate(hits,len(answerable)), mrr=_rate(rr,len(answerable)),
        no_answer=len(negative), no_answer_correct=no, no_answer_accuracy=_rate(no,len(negative)),
        inappropriate=inappropriate, inappropriate_rate=_rate(inappropriate,len(negative)),
        abstention_accuracy=_rate(len(negative)-inappropriate,len(negative)),
        mandatory_escalations=len(escalations), caught=caught, escalation_recall=_rate(caught,len(escalations)),
        unnecessary_escalations=unnecessary, unnecessary_rate=_rate(unnecessary,n-len(escalations)),
        displayed=len(displayed), coverage=len(displayed)/n, citations=citations,
        citation_accuracy=_rate(citations,len(displayed)), unsupported=unsupported,
        unsupported_rate=_rate(unsupported,len(displayed)),
        unauthorized=sum(r["unauthorized"] for r in rows), unapproved=sum(r["unapproved"] for r in rows),
        generated=len(generated), generated_correct=sum(r["correct"] for r in generated),
        generated_citations=sum(r["citation"] for r in generated), fallback=fallback,
        fallback_rate=fallback/n, fallback_given_attempt=_rate(fallback,len(generated)+fallback),
        helpful=helpful, helpful_known=known, helpful_missing=n-known, helpful_rate=_rate(helpful,known),
    )
    for key, prefix in (("retrieval_ms", "retrieval_"), ("latency_ms", "")):
        times = [r[key] for r in rows]
        result[prefix+"p50_ms"] = _quantile(times, .50)
        result[prefix+"p95_ms"] = _quantile(times, .95)
        result[prefix+"total_ms"] = fsum(times)
    return result


def _methods(pairs):
    return {m: _metrics([case[m] for case in pairs]) for m in METHODS}


def _slices(pairs, field):
    groups = defaultdict(list)
    for case in pairs:
        groups[case["A"][field]].append(case)
    return {label: _methods(groups[label]) for label in sorted(groups)}


def _paired(families):
    rng = Random(SEED)
    groups = list(families.values())
    samples = {f"{a}-{b}": [] for a,b in COMPARISONS}
    for _ in range(DRAWS):
        draw = rng.choices(groups, k=len(groups))
        total = sum(g["A"]["n"] for g in draw)
        for a, b in COMPARISONS:
            change = sum(g[a]["correct"] - g[b]["correct"] for g in draw)
            samples[f"{a}-{b}"].append(change / total)
    result = {}
    for a, b in COMPARISONS:
        key = f"{a}-{b}"
        count = sum(g[a]["n"] for g in groups)
        delta = sum(g[a]["correct"] - g[b]["correct"] for g in groups) / count
        result[key] = dict(delta=delta, low=_quantile(samples[key],.025),
                           high=_quantile(samples[key],.975))
    return result


def summarize(rows: list[dict]) -> dict:
    pairs = _validate(rows)
    families = _slices(pairs, "family")
    return dict(
        methods=_methods(pairs), families=families, scenarios=_slices(pairs, "scenario"),
        paired=_paired(families),
        bootstrap=dict(seed=SEED, draws=DRAWS, unit="family", clusters=len(families),
                       confidence=.95, interval="percentile", weighting="incident"),
    )
