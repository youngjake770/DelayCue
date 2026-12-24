"""Closed SQLAlchemy statements. Data values bind separately from table metadata."""
from sqlalchemy import bindparam, column, func, select, text

# The authorized incident and current database principal determine the scope.
_FIELDS = ("id", "code", "edition", "title", "step", "expected", "stop", "effective", "expires")
_ELIGIBLE = text("""
select p.* from procedure_version p
join company b using(tenant)
join incident i on i.tenant=p.tenant and i.id=:case
join shipment s on s.tenant=i.tenant and i.shipment=s.id
where p.tenant=dc_tenant() and p.active and b.clock>=p.effective and b.clock<p.expires
and p.workflow='delivery' and p.carrier=s.carrier and p.shipment_type='split' and s.parcels=2 and s.scans=1
and p.issue='scan' and b.clock-b.sync_at between interval '0 minutes' and interval '10 min'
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
