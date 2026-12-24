create table incident (
 tenant text default dc_tenant(), id uuid default gen_random_uuid(), shipment uuid not null,
 kind text not null default 'report' check (kind in ('report','risk')),
 reporter text not null default dc_actor(), owner text not null default dc_actor(), handed_by text,
 state text not null default 'open' check(state in ('open','acknowledged','snoozed','dismissed','resolved','escalated','handed_off')),
 rev integer not null default 1 check(rev>0),
 issue text not null, expected text not null, tried text not null,
 opened timestamptz not null, due timestamptz not null,
 primary key(tenant,id), unique(tenant,shipment,kind),
 foreign key(tenant,shipment) references shipment, foreign key(tenant,owner) references member,
 foreign key(tenant,reporter) references member, foreign key(tenant,handed_by) references member
);
create table incident_event (
 tenant text default dc_tenant(), incident uuid, rev int, actor text not null default dc_actor(),
 action text not null, body text not null, at timestamptz not null, id uuid not null default gen_random_uuid(),
 primary key(tenant,incident,rev), unique(tenant,id),
 foreign key(tenant,incident) references incident on delete cascade
);
alter table incident enable row level security;
alter table incident force row level security;
alter table incident_event enable row level security;
alter table incident_event force row level security;
create policy visible_cases on incident for select using (tenant=dc_tenant() and
 (dc_role() in ('lead','engineer','worker') or
 (dc_role()='employee' and dc_actor() in (reporter,owner,handed_by))));
create policy file_case on incident for insert with check (tenant=dc_tenant() and
 dc_role() in ('lead','employee') and reporter=dc_actor() and owner=dc_actor() and kind='report');
create policy edit_case on incident for update using (tenant=dc_tenant() and
 (dc_role() in ('lead','worker') or (dc_role()='employee' and owner=dc_actor())))
 with check(tenant=dc_tenant() and (dc_role() in ('lead','worker') or
 (dc_role()='employee' and (owner=dc_actor() or (owner=tenant||'-lead' and handed_by=dc_actor())))));
create policy see_events on incident_event for select using(tenant=dc_tenant() and
 exists(select 1 from incident i where i.id=incident_event.incident and i.tenant=incident_event.tenant));
create policy add_events on incident_event for insert with check(tenant=dc_tenant() and actor=dc_actor() and
 exists(select 1 from incident i where i.id=incident_event.incident and i.tenant=incident_event.tenant
 and i.rev=incident_event.rev and (dc_role() in ('lead','worker') or
 (dc_role()='employee' and dc_actor() in (i.owner,i.handed_by)))));
grant select on incident,incident_event to dc_runtime,dc_worker;
grant insert(shipment,issue,expected,tried,opened,due) on incident to dc_runtime;
grant update(state,rev,owner,handed_by,due) on incident to dc_runtime;
grant update(state,rev) on incident to dc_worker;
grant insert(incident,rev,action,body,at) on incident_event to dc_runtime,dc_worker;
