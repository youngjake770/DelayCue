create table suggestion (
 tenant text default dc_tenant(), case_id uuid, version uuid, viewer text default dc_actor(),
 at timestamptz not null, primary key(tenant,case_id,version,viewer),
 foreign key(tenant,case_id) references incident on delete cascade,
 foreign key(tenant,version) references procedure_version on delete cascade,
 foreign key(tenant,viewer) references member);
create table feedback(
 tenant text default dc_tenant(), case_id uuid, version uuid, viewer text default dc_actor(),rating text check(rating in ('worked','helpful','ineffective','unsafe')),at timestamptz not null,
 primary key(tenant,case_id,version,viewer,rating),
 foreign key(tenant,case_id,version,viewer) references suggestion on delete cascade);
alter table suggestion enable row level security;
alter table suggestion force row level security;
alter table feedback enable row level security;
alter table feedback force row level security;
create policy own_display on suggestion using(tenant=dc_tenant() and viewer=dc_actor() and exists(select 1 from incident where id=case_id))
 with check(tenant=dc_tenant() and viewer=dc_actor() and exists(select 1 from incident where id=case_id) and exists(select 1 from procedure_version where id=version and active));
create policy own_feedback on feedback using(tenant=dc_tenant() and (viewer=dc_actor() or dc_role()='engineer'))
 with check(tenant=dc_tenant() and viewer=dc_actor() and exists(select 1 from suggestion s where s.case_id=feedback.case_id and s.version=feedback.version));
grant select,insert on suggestion,feedback to dc_runtime;
