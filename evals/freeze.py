"""Immutable pre-registration. Never regenerate it when rerunning an evaluation."""
from hashlib import sha256
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/"evals"
LOCK=HERE/"frozen-1.2.json"
inputs=['evals/heldout.json','evals/plan.json','evals/rubric.md','config/encoder.json','config/generator.json',
        'config/search.json','fixtures/sites.json','migrations/005.sql','migrations/009.sql',
        'src/delaycue/domain/rule.py','src/delaycue/retrieval/__init__.py','src/delaycue/retrieval/index.py',
        'src/delaycue/assistant/__init__.py','src/delaycue/assistant/grounding.py','src/delaycue/assistant/model.py',
        'tests/search.py','src/delaycue/api/cases.py','evals/replay.py','evals/statistics_report.py']

inputs += ["evals/frozen.json", "evals/plan-1.2.json", "evals/freeze.py",
           "src/delaycue/retrieval/queries.py", "src/delaycue/db.py"]


def digests():
    actual = {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in inputs}
    original = json.loads((HERE/"frozen.json").read_bytes())
    changed = {p for p, value in original.items() if actual.get(p) != value}
    if changed != {"evals/replay.py", "src/delaycue/retrieval/__init__.py",
                   "src/delaycue/retrieval/index.py"}:
        raise ValueError("Unexpected change from the original benchmark")
    plan = json.loads((HERE/"plan.json").read_bytes())
    if json.loads((HERE/"plan-1.2.json").read_bytes()) != {**plan, "version":"1.2"}:
        raise ValueError("Security replay must preserve the original thresholds and design")
    return actual


def verify(expected=None):
    if expected is None:
        expected = json.loads(LOCK.read_bytes())
    if expected != digests():
        raise ValueError("Benchmark inputs differ from the security replay freeze")


if __name__ == "__main__":
    frozen = digests()
    with LOCK.open("x") as f:
        json.dump(frozen, f, indent=2)
