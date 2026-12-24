"""Refusal and binding checks for the security maintenance rerun."""
from pathlib import Path
import stat

import pytest


@pytest.mark.suite("environment-boundary")
def test_private_socket_root(tmp_path):
    from delaycue import db
    base = Path(db.RUNNER_ROOT)
    assert base.is_mount() and base.resolve(strict=True)==base
    assert db.SOCKET==db.TEST_SOCKET==str(base/"source")
    assert db.RECOVERY_SOCKET==str(base/"restore")
    for path in (base,Path(db.SOCKET)):
        assert stat.S_IMODE(path.stat().st_mode)==0o700
        db.private_directory(path)
    with pytest.raises(PermissionError):
        db.connect("dc_runtime","/tmp/dc-test")
    with pytest.raises(PermissionError):
        db.connect("dc_runtime","/tmp/dc-recovery")
    with pytest.raises(PermissionError):
        db.connect("dc_runtime","/run/delaycue-test/other")
    shared = tmp_path/"shared"
    shared.mkdir()
    shared.chmod(0o755)
    with pytest.raises(PermissionError):
        db.private_directory(shared)
    link = tmp_path/"alias"
    link.symlink_to(db.TEST_SOCKET, target_is_directory=True)
    with pytest.raises(PermissionError):
        db.private_directory(link)


@pytest.mark.suite("scoped-retrieval")
def test_typed_retrieval_statements():
    from sqlalchemy.dialects.postgresql import dialect
    from delaycue.retrieval import queries
    for invalid in (None, 385, "192", 384.0, "unapproved"):
        with pytest.raises(ValueError):
            queries.embedding_queries(invalid)
    for dimension in (192,384):
        statements = queries.embedding_queries(dimension)
        for query in (statements.write, statements.ready, statements.quality, statements.search):
            compiled = query.compile(dialect=dialect())
            assert ("chunk_embedding_192" in str(compiled)) == (dimension==192)
            assert "chunk_embedding" in str(compiled)
            assert "g" in compiled.params
        for query in (queries.LEXICAL, queries.CURRENT, queries.COUNT, queries.EXISTS, statements.search):
            compiled = query.compile(dialect=dialect())
            assert "AS MATERIALIZED" in str(compiled)
            assert "case" in compiled.params
        assert "words" in queries.LEXICAL.compile(dialect=dialect()).params
        assert "q" in statements.search.compile(dialect=dialect()).params
