create table usage_event(
 tenant text default dc_tenant(),case_id uuid,version uuid,kind text check(kind in
 ('display','attempt','helpful','ineffective','unsafe','worked','resolved','failed','unknown','escalated','reopened')),
 actor text not null default dc_actor(),at timestamptz not null,revision int not null default 1,
 evidence text, primary key(tenant,case_id,version,kind,revision),
 foreign key(tenant,case_id) references incident on delete cascade,
 foreign key(tenant,version) references procedure_version,
 foreign key(tenant,actor) references member);
create unique index outcome_revision on usage_event(tenant,case_id,version,revision) where kind in ('resolved','failed','unknown');
create table help_request(tenant text default dc_tenant(),id uuid default gen_random_uuid(),case_id uuid,
 at timestamptz not null,matched bool not null,escalated bool not null,primary key(tenant,id),
 foreign key(tenant,case_id) references incident on delete cascade);
alter table usage_event enable row level security;
alter table usage_event force row level security;
alter table help_request enable row level security;
alter table help_request force row level security;
create policy usage_read on usage_event for select using(tenant=dc_tenant() and dc_role()='engineer');
create policy usage_confirm on usage_event for insert with check(tenant=dc_tenant() and dc_role()='engineer'
 and actor=dc_actor() and kind in ('resolved','failed','unknown') and exists(select 1 from incident i where i.id=case_id and dc_actor() not in(i.reporter,i.owner)));
create policy requests_read on help_request for select using(tenant=dc_tenant() and dc_role()='engineer');
create policy request_log on help_request for insert with check(tenant=dc_tenant() and exists(select from incident i where i.id=case_id) and dc_role() in ('lead','employee'));
grant select,insert on usage_event,help_request to dc_runtime;
create function dc_measure() returns trigger language plpgsql security definer set search_path=pg_catalog,public as $$
declare event text; cid uuid; vid uuid; who text;
begin
 if tg_table_name='incident_event' then
   cid:=new.incident;
   event:=case new.action when 'attempt' then 'attempt' when 'handoff' then 'escalated' when 'escalate' then 'escalated' when 'reopen' then 'reopened' end;
   if event is null then return new; end if;
   select version,viewer into vid,who from suggestion where tenant=new.tenant and case_id=cid and at<=new.at
    and (viewer=new.actor or new.actor='service' or event in ('reopened','escalated')) order by at desc,version desc limit 1;
   if vid is null then return new; end if;
 else
   cid:=new.case_id; vid:=new.version; who:=new.viewer;
   if tg_table_name='suggestion' then event:='display'; else event:=new.rating; end if;
 end if;
 insert into usage_event(tenant,case_id,version,actor,at,kind) values(new.tenant,cid,vid,who,new.at,event) on conflict do nothing;
 if event in ('worked','helpful','ineffective') then
    insert into usage_event(tenant,case_id,version,actor,at,kind) values(new.tenant,cid,vid,who,new.at,'attempt') on conflict do nothing;
 end if;
 return new;
end $$;
create trigger measure_use after insert on suggestion for each row execute function dc_measure();
create trigger measure_feedback after insert on feedback for each row execute function dc_measure();
create trigger measure_case after insert on incident_event for each row execute function dc_measure();
