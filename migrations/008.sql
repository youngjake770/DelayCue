create table inference_trace(tenant text default dc_tenant(),id uuid default gen_random_uuid(),
 version uuid, mode text not null, encoder text, generator text,
 duration_ms int check(duration_ms>=0), result text not null,
 at timestamptz not null,primary key(tenant,id),foreign key(tenant) references company,
 foreign key(tenant,version) references procedure_version);
alter table inference_trace enable row level security;
alter table inference_trace force row level security;
create policy trace_read on inference_trace for select using(tenant=dc_tenant() and dc_role()='engineer');
create policy trace_add on inference_trace for insert with check(tenant=dc_tenant() and dc_role() in ('lead','employee'));
grant select,insert on inference_trace to dc_runtime;
