create table fact(
 tenant text,entity uuid,source text,revision int check(revision>0),event timestamptz not null,received timestamptz not null,watermark timestamptz not null,payload jsonb not null,
 id uuid default gen_random_uuid(),prior uuid,
 primary key(tenant,id), unique(tenant,entity,source,revision),
 foreign key(tenant,entity) references shipment, foreign key(tenant,prior) references fact,
 check(event<=received and watermark<=received and (revision=1)=(prior is null))
);
alter table fact enable row level security;
alter table fact force row level security;
create policy visible on fact using(tenant=dc_tenant() and dc_role() in ('employee','lead','worker','engineer')) with check(false);
grant select on fact to dc_runtime,dc_worker;
grant update(clock,sync_at,epoch) on company to dc_runtime;
