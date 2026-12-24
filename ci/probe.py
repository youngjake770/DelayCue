"""Read the installed generation in the disposable, networkless candidate."""
from pathlib import Path
import json
import sys

sys.path.insert(0,"tests")
from search import corpus
from support import scope, sql

corpus()
with scope("a-eng") as (c, _):
    observed = sql(c, """select generation,revision,dimension,preprocessing
        from embedding_generation where active""").mappings().one()
Path("build/reports/installed-index.json").write_text(json.dumps(dict(observed)))
