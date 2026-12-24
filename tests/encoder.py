"""Real pinned CPU inference, including both sides of the tokenizer boundary."""
import math

import pytest

from delaycue.retrieval import encoder


@pytest.mark.suite("real-pgvector")
def test_local_encoder_semantic_and_normalized():
    assert encoder.available(), "Run make models-prepare with the pinned encoder assets"
    assert encoder.revision() == "751bff37182d3f1213fa05d7196b954e230abad9"
    same, similar, other = encoder.encode([
        "Two parcels were collected but one scan is missing.",
        "A package has no carrier acceptance record.",
        "The warehouse schedules its annual roof inspection.",
    ])
    for vector in (same, similar, other):
        assert len(vector) == 384 and all(map(math.isfinite, vector))
        assert math.hypot(*vector) == pytest.approx(1.0, abs=1e-5)
    assert math.sumprod(same, similar) > math.sumprod(same, other)
    assert encoder.encode(["Two\nparcels"])[0] == encoder.encode(["Two parcels"])[0]


@pytest.mark.suite("real-pgvector")
def test_encoder_rejects_truncation():
    assert len(encoder.encode(["box " * 254])[0]) == 384
    for invalid in (["box " * 255], [""], [" "], [], ["box", "\t"]):
        with pytest.raises(ValueError):
            encoder.encode(invalid)


@pytest.mark.suite("real-pgvector")
def test_corrupt_asset_disables_loaded_encoder(tmp_path, monkeypatch):
    assert encoder.available()
    # Exercise integrity independently of whether a model has already been loaded.
    for name in ("model_int8.onnx", "tokenizer.json"):
        body = (encoder.MODEL_DIR / name).read_bytes()
        (tmp_path / name).write_bytes(body[:-1] + bytes([body[-1] ^ 1]) if name.endswith("json") else body)
    monkeypatch.setattr(encoder, "MODEL_DIR", tmp_path)
    assert not encoder.available()
    with pytest.raises(RuntimeError, match="encoder"):
        encoder.encode(["carrier record"])
