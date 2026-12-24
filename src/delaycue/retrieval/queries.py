"""Closed SQLAlchemy statements. Data values bind separately from table metadata."""
from typing import NamedTuple
from types import MappingProxyType

from sqlalchemy import Float, Integer, and_, bindparam, column, func, select, table, text
from sqlalchemy.dialects.postgresql import ARRAY, aggregate_order_by, insert
from sqlalchemy.sql import Executable


# The authorized incident and the current database principal determine the scope
# for every reader, including a presence probe before encoding any question.
_FIELDS = ("id", "code", "edition", "title", "step", "expected", "stop", "effective", "expires")
_ELIGIBLE = text("""
select p.* from procedure_version p
join company b using(tenant)
join incident i on i.tenant=p.tenant and i.id=:case
join shipment s on s.tenant=i.tenant and i.shipment=s.id
where p.tenant=dc_tenant() and p.active and b.clock>=p.effective and b.clock<p.expires
and p.workflow='delivery' and p.carrier=s.carrier and p.shipment_type='split' and s.parcels=2 and s.scans=1
and p.issue=s.service_issue and p.issue='scan' and b.clock-b.sync_at between interval '0 minutes' and interval '10 min'
and b.clock-s.checked_at between interval '0 minutes' and interval '10 min'
and i.state not in ('dismissed','resolved') and i.due>b.clock
and dc_role() in ('lead','employee')
""").columns(*(column(k) for k in (*_FIELDS, "tenant", "terms"))).cte("eligible").prefix_with("MATERIALIZED")
_p = _ELIGIBLE.c
_query = text("to_tsquery('english', :words)")
_score = func.ts_rank_cd(_p.terms, _query).label("score")
LEXICAL = (select(_p.id, _score).where(_p.terms.bool_op("@@")(_query))
           .order_by(_score.desc(), _p.id).limit(20))
CURRENT = select(*(_p[k] for k in _FIELDS)).where(_p.id == bindparam("id"))
COUNT = select(func.count()).select_from(_ELIGIBLE).where(_p.code == "SPLIT")
EXISTS = select(_p.id).limit(1)


class EmbeddingQueries(NamedTuple):
    write: Executable
    ready: Executable
    quality: Executable
    search: Executable


def _statements(embeddings) -> EmbeddingQueries:
    chunks = table("procedure_chunk", *(column(k) for k in
                   ("tenant", "version", "ordinal", "digest", "total")))
    generations = table("embedding_generation", column("tenant"), column("generation"), column("active"))
    e, k, g = embeddings.c, chunks.c, generations.c
    vector = text("cast(:q as vector)")
    distance = e.embedding.op("<=>", return_type=Float)(vector)
    generation = e.generation == bindparam("g")
    write = insert(embeddings).values(
        version=bindparam("v"), ordinal=bindparam("n"), digest=bindparam("h"),
        generation=bindparam("g"), embedding=vector,
    ).on_conflict_do_nothing()
    ready = (select(func.count() == func.max(k.total))
             .select_from(chunks.join(embeddings, and_(
                 e.tenant == k.tenant, e.version == k.version,
                 e.ordinal == k.ordinal, e.digest == k.digest)))
             .where(e.version == bindparam("v"), generation, e.ready))
    quality = select(distance <= 0.001).where(
        generation, e.version == bindparam("id"), e.ordinal == bindparam("n"), e.ready)
    score = (1 - func.min(distance)).label("score")
    steps = func.array_agg(aggregate_order_by(e.ordinal, distance, e.ordinal), type_=ARRAY(Integer))
    search = (select(_p.id, score, steps[1].label("step_id"))
              .select_from(_ELIGIBLE.join(embeddings, and_(
                  e.tenant == _p.tenant, e.version == _p.id))
                  .join(generations, and_(g.tenant == e.tenant, g.generation == e.generation)))
              .where(g.active, generation, e.ready)
              .group_by(_p.id).order_by(score.desc(), _p.id).limit(20))
    return EmbeddingQueries(write, ready, quality, search)


_COLUMNS = ("tenant", "version", "ordinal", "digest", "generation", "embedding", "ready")
_BY_DIMENSION = MappingProxyType({
    384: _statements(table("chunk_embedding", *(column(k) for k in _COLUMNS))),
    192: _statements(table("chunk_embedding_192", *(column(k) for k in _COLUMNS))),
})


def embedding_queries(dimension: int) -> EmbeddingQueries:
    if type(dimension) is not int or dimension not in _BY_DIMENSION:
        raise ValueError("Unknown embedding dimension")
    return _BY_DIMENSION[dimension]
