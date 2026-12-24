"""Exact, authorized pgvector search and replayable publication indexing.

A version is the unit of recovery. Its bounded set of step vectors is committed
together. The outbox and ready ordinal keys are the cursor across publications.
"""
from hashlib import sha256
import json
from math import isfinite, sqrt
import os
import re
from uuid import UUID

from ..db import sql
from ..identity import audit
from . import queries, safe_query
from .encoder import available, encode, revision

PREP = {384: "mean-l2-v1", 192: "mean-prefix192-l2-v1"}


def online(c) -> bool:
    return (os.getenv("DELAYCUE_VECTOR") != "off" and bool(sql(c, """
        select exists(select from pg_extension where extname='vector' and extversion='0.8.7')
        and to_regclass('public.chunk_embedding') is not null""").scalar()) and available())


def _space(c, generation=None):
    row = sql(c, """select generation,dimension,preprocessing from embedding_generation
         where revision=:revision and case when cast(:g as integer) is null
         then active else generation=:g end""", revision=revision(), g=generation).first()
    if row and PREP.get(row.dimension) == row.preprocessing:
        return row
    return None


def _project(values, dimension):
    if len(values) != 384 or not all(map(isfinite, values)):
        raise ValueError("Invalid encoder output")
    # A separately versioned prefix projection exercises a different storage
    # dimension. It is never compared to the original 384-dimensional space.
    vec = values[:dimension]
    norm = sqrt(sum(x*x for x in vec))
    if norm < 1e-9 or not isfinite(norm):
        raise ValueError("Invalid vector norm")
    return json.dumps([x/norm for x in vec], allow_nan=False)


def _units(row):
    checks = row.step.splitlines()
    if not 1 <= len(checks) <= 8:
        raise ValueError("Split the checklist before publication")
    for step in checks:
        fields = (row.title, row.symptom, row.aliases, step, row.expected, row.stop, row.prerequisite)
        unit = " ".join(" ".join(fields).split())
        if not step.strip() or re.search(r"[@#<>]|\d{4,}|https?:|\b(?:password|secret|token|api.key)\b", unit, re.I):
            raise ValueError("Unsafe retrieval unit")
        yield unit


def index(c, ref: UUID) -> None:
    if sql(c, "select dc_role()").scalar() != "worker":
        raise PermissionError("Indexing requires a service grant")
    source = sql(c, """select title,symptom,aliases,step,expected,stop,prerequisite
        from procedure_version where id=:ref and active""", ref=ref).first()
    if not source:
        return
    if not online(c):
        raise RuntimeError("Semantic indexing unavailable")
    sql(c, "select dc_build_space(1,:model,384,:prep)", model=revision(), prep=PREP[384])
    spaces = sql(c, """select generation,dimension,preprocessing from embedding_generation
        where revision=:model order by generation""", model=revision()).all()
    if not spaces:
        raise RuntimeError("Prepare a new encoder generation first")
    units = list(_units(source))
    vectors = encode(units)
    if not sql(c, "select dc_index_commit(:id)", id=ref).scalar():
        return
    for n, (unit, values) in enumerate(zip(units, vectors, strict=True), start=1):
        digest = sha256(unit.encode()).hexdigest()
        sql(c, """insert into procedure_chunk(version,ordinal,digest,total)
            values(:v,:n,:h,:total) on conflict do nothing""",
            v=ref, n=n, h=digest, total=len(units))
        for g, dim, prep in spaces:
            if prep != PREP[dim]:
                raise ValueError("Unrecognized generation")
            c.execute(queries.embedding_queries(dim).write, {
                "v":ref, "n":n, "h":digest, "g":g, "q":_project(values, dim),
            })


def ready(c, version_id: UUID) -> bool:
    space = _space(c) if online(c) else None
    if not space:
        return False
    statement = queries.embedding_queries(space.dimension).ready
    return bool(c.execute(statement, {"v":version_id, "g":space.generation}).scalar())


def vector(c, case_id: UUID, question: str):
    words = safe_query(question)
    if not words or not online(c):
        return []
    space = _space(c)
    if not space or not c.execute(queries.EXISTS, {"case":case_id}).first():
        return []
    statement = queries.embedding_queries(space.dimension).search
    query = _project(encode([words])[0], space.dimension)
    return c.execute(statement, {"case":case_id, "q":query, "g":space.generation}).all()


def _engineer(c):
    if sql(c, "select dc_role()").scalar() != "engineer":
        raise PermissionError("Engineering access required")
    if not online(c):
        raise RuntimeError("Vector path unavailable")


def prepare(c, generation: int, dimension: int = 384):
    _engineer(c)
    queries.embedding_queries(dimension)
    if not 2 <= generation <= 1000:
        raise ValueError("Invalid standby generation")
    sql(c, "select dc_build_space(:g,:r,:d,:p)", g=generation, r=revision(),
        d=dimension, p=PREP[dimension])
    space = _space(c, generation)
    if not space or space.dimension != dimension:
        raise ValueError("A generation is immutable")
    audit(c, "index.prepare", version=generation)


def switch(c, generation: int):
    _engineer(c)
    epoch = sql(c, "select epoch from company").scalar_one()
    space = _space(c, generation)
    if not space:
        raise ValueError("Unknown or incompatible generation")
    # Quality sentinel. A fresh encode of each canonical unit must retrieve
    # its own stored vector at cosine similarity >= .999. This checks drift,
    # not generalization. Ranking quality is measured separately.
    for row in sql(c, "select * from procedure_version order by id").all():
        units = list(_units(row))
        for n, vec in enumerate(encode(units), start=1):
            statement = queries.embedding_queries(space.dimension).quality
            good = c.execute(statement, {
                "q":_project(vec, space.dimension), "g":generation, "id":row.id, "n":n,
            }).scalar()
            if not good:
                raise ValueError("Incomplete or degraded generation")
    if not sql(c, "select dc_switch_space(:g,:r,:e)", g=generation, r=revision(), e=epoch).scalar():
        raise ValueError("Generation changed or incomplete")
    audit(c, "index.switch", version=generation)
