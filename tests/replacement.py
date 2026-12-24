"""Exercise a new real CPU encoder pipeline without changing frozen serving defaults."""
import json
from pathlib import Path
from uuid import UUID
import pytest

from delaycue.db import sql
from delaycue.retrieval import encoder, index, rank
from delaycue.workers.queue import dispatch
from search import corpus
from support import scope
from test_C05 import PARAPHRASE, review_item


def cls_encode(texts):
    """Standby uses the CLS token state in place of masked mean pooling."""
    import numpy as np
    tokenizer, session = encoder._model()
    vectors = []
    for text in texts:
        ids = tokenizer.encode(" ".join(text.split()), add_special_tokens=True).ids
        if len(ids) > encoder.MAX_TOKENS or len(ids) <= 2:
            raise ValueError("Invalid standby input")
        tokens = np.asarray([ids], dtype=np.int64)
        states, = session.run(["last_hidden_state"], dict(input_ids=tokens,
            attention_mask=np.ones_like(tokens), token_type_ids=np.zeros_like(tokens)))
        vector = states[0,0,:]
        assert vector.shape == (384,) and np.isfinite(vector).all()
        norm = np.linalg.norm(vector)
        assert norm > 0
        vectors.append((vector/norm).tolist())
    return vectors


@pytest.mark.suite("full-regression")
def test_replace_encoder_pipeline_and_roll_back(monkeypatch):
    _, _, eng, _, case, item = corpus()
    target, incident = UUID(item["version"]), UUID(case["id"])
    with scope("a-ben") as (c, _):
        assert target in rank(c, incident, PARAPHRASE, "vector")
    assert cls_encode([PARAPHRASE]) != encoder.encode([PARAPHRASE])
    # Swap the encoder interface in this disposable process. Both implementations
    # consume the real verified graph and tokenizer. No response fixtures.
    with monkeypatch.context() as deployment:
        deployment.setattr(index, "revision", lambda: encoder.revision()+"-cls")
        deployment.setattr(index, "encode", cls_encode)
        deployment.setitem(index.PREP, 384, "cls-l2-v1")
        with scope("a-eng") as (c, _):
            index.prepare(c, 3, 384)
            with pytest.raises(ValueError):
                index.switch(c, 3)
        with scope("a-ben") as (c, _):
            assert not index.vector(c, incident, PARAPHRASE)
        while dispatch({"index":index.index}):
            pass
        with scope("a-eng") as (c, _):
            index.switch(c, 3)
            assert sql(c, "select count(*) from chunk_embedding where generation=3").scalar()==6
        with scope("a-ben") as (c, _):
            top = rank(c, incident, PARAPHRASE, "vector")
            assert top
            position = top.index(target)+1 if target in top else None
    with scope("a-ben") as (c, _):
        assert not index.vector(c, incident, PARAPHRASE)
    with scope("a-eng") as (c, _):
        index.switch(c, 1)
    with scope("a-ben") as (c, _):
        assert target in rank(c, incident, PARAPHRASE, "vector")
    assert review_item(eng, item, "revoke")["status"]=="revoked"
    with scope("a-eng") as (c, _):
        assert not sql(c, "select count(*) from chunk_embedding where version=:id",id=target).scalar()
    Path("build/reports/replacement.json").write_text(json.dumps(dict(
        encoder=encoder.revision(), initial="mean-l2-v1", standby="cls-l2-v1",
        standby_rank_at_3=position, generation_after_rollback=1,
        purpose="Migration rehearsal only. Same weights and different pooling.",
        withdrawn_rows=0),indent=2))
