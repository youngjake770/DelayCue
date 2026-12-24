-- Denial is transactionally distinct from cleaning up active copies. The
-- ledger survives deletion of the article and can be replayed into a restore.
create table removal(
 tenant text references company, version uuid, triggered timestamptz not null,
 due timestamptz not null, completed timestamptz, overdue boolean not null default false,
 cause text not null default 'revoked', edition int not null default 1,
 primary key(tenant,version), check(due=triggered+interval '5 minutes')
);
alter table removal enable row level security;
alter table removal force row level security;
create policy removal_history on removal using(
 tenant=dc_tenant() and dc_role() in ('engineer','auditor')) with check(false);
grant select on removal to dc_runtime;

create function dc_log_retirement() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare instant timestamptz;
begin
 select least(clock,new.expires) into instant from company where tenant=new.tenant;
 insert into removal(tenant,version,triggered,due,cause,edition)
  values(new.tenant,new.id,instant,instant+interval '5 minutes',coalesce(new.retirement,'revoked'),new.edition)
  on conflict do nothing;
 update dc_job set state='cancelled',lease=null,lease_until=null
   where tenant=new.tenant and ref=new.id and kind='index' and state in ('ready','leased');
 delete from conversation c using suggestion s where s.tenant=new.tenant and s.version=new.id
   and (c.tenant,c.case_id,c.actor)=(s.tenant,s.case_id,s.viewer);
 if new.retirement='expired' then
    update submission set status='revoked',rev=rev+1,reason='Review expired.'
     where tenant=new.tenant and version=new.id and status='published';
 end if;
 return new;
end $$;
create trigger retirement after update of active on procedure_version
 for each row when(old.active and not new.active) execute function dc_log_retirement();

-- The clock can jump or rewind. Once expiry has been observed, rewinding
-- the simulation must never make the previous edition readable again.
create function dc_expire_procedures() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 update procedure_version set active=false,retirement='expired'
  where tenant=new.tenant and active and expires<=new.clock;
 return new;
end $$;
create trigger expire_procedures after update of clock on company
 for each row execute function dc_expire_procedures();

create function dc_forget_fix() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 new.fix:=''; new.applies:=''; new.excludes:=''; new.verified:='';
 update review_decision set evidence='',reason='Removed'
  where tenant=new.tenant and submission_id=new.id;
 return new;
end $$;
create trigger forget_fix before update of status on submission
 for each row when(new.status='withdrawn') execute function dc_forget_fix();

-- No EXECUTE grant on this cross-tenant routine. Only the privileged restore
-- role, scoped purge wrapper and fixed maintenance schedule may call it.
create function dc_remove(t text,vid uuid) returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare record_to_remove removal; finish timestamptz;
begin
 select * into record_to_remove from removal where tenant=t and version=vid for update;
 if not found then raise exception 'Missing removal ledger'; end if;
 select greatest(clock,record_to_remove.triggered) into finish from company where tenant=t;
 update procedure_version set active=false,retirement=record_to_remove.cause,
   title='',symptom='',aliases='',step='',expected='',stop='',prerequisite='',escalation='',
   owner='',workflow='',carrier='',issue='',shipment_type=''
   where tenant=t and id=vid;
 -- FK cascades cover every embedding dimension, even the inactive generation.
 delete from procedure_chunk where tenant=t and version=vid;
 delete from conversation c using suggestion s where s.tenant=t and s.version=vid
   and (c.tenant,c.case_id,c.actor)=(s.tenant,s.case_id,s.viewer);
 delete from help_request h using suggestion s where s.tenant=t and s.version=vid
   and h.matched and (h.tenant,h.case_id)=(s.tenant,s.case_id);
 delete from inference_trace where tenant=t and version=vid;
 delete from usage_event where tenant=t and version=vid;
 delete from suggestion where tenant=t and version=vid;
 update review_decision r set reason='Removed',evidence='' from submission s
  where s.tenant=t and s.version=vid and (r.tenant,r.submission_id)=(s.tenant,s.id);
 update submission set fix='',applies='',excludes='',verified='',reason='Procedure removed.',
   status=case when status='published' then 'revoked' else status end
   where tenant=t and version=vid;
 delete from dc_job where tenant=t and ref=vid and
    (kind='index' or (kind='purge' and state<>'leased'));
 if record_to_remove.completed is null then
   if finish>record_to_remove.due then
     insert into audit(tenant,actor,action,reason,rev,at)
      values(t,'service','purge.overdue','Operations intervention required',record_to_remove.edition,finish);
   end if;
   update removal set completed=finish,overdue=finish>due where tenant=t and version=vid;
   insert into audit(tenant,actor,action,reason,rev,at)
    values(t,'service','purge.complete','Active copies removed',record_to_remove.edition,finish);
 end if;
end $$;

create function dc_worker_purge(vid uuid) returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 if exists(select from removal where tenant=dc_tenant() and version=vid and completed is null)
 then perform dc_remove(dc_tenant(),vid); end if;
end $$;

-- Privacy processing cannot depend on a former contributor retaining access.
-- This cross-tenant schedule has no parameters, data return or dynamic SQL.
create function dc_maintenance() returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare entry removal;
begin
 update procedure_version v set active=false,retirement='expired' from company c
   where v.tenant=c.tenant and v.active and v.expires<=c.clock;
 for entry in select * from removal where completed is null order by due limit 100 for update skip locked loop
   perform dc_remove(entry.tenant,entry.version);
 end loop;
 delete from session_grant where expires<=now();
 delete from quota where minute<=now()-interval '2 hours';
 delete from conversation a using company c where a.tenant=c.tenant
   and a.last_use+make_interval(mins=>c.chat_idle_minutes)<=c.clock;
 update submission s set status='withdrawn',reason='Review window closed.',rev=rev+1 from company c
   where s.tenant=c.tenant and s.status in ('pending','details','declined') and s.submitted<=c.clock-interval '30 days';
 delete from dc_job j using incident_event e,incident i,company c
   where j.kind='timer' and (j.tenant,j.ref)=(e.tenant,e.id)
   and (e.tenant,e.incident)=(i.tenant,i.id) and c.tenant=i.tenant and i.state in ('resolved','dismissed')
   and (select max(ev.at) from incident_event ev where (ev.tenant,ev.incident)=(i.tenant,i.id))<=c.clock-interval '30 days';
 delete from incident i using company c where i.tenant=c.tenant and i.state in ('resolved','dismissed')
   and (select max(e.at) from incident_event e where (e.tenant,e.incident)=(i.tenant,i.id))<=c.clock-interval '30 days';
 delete from inference_trace t using company c where t.tenant=c.tenant and t.at<=c.clock-interval '90 days';
 delete from help_request h using company c where h.tenant=c.tenant and h.at<=c.clock-interval '90 days';
 delete from usage_event u using company c where u.tenant=c.tenant and u.at<=c.clock-interval '90 days';
 delete from suggestion s using company c where s.tenant=c.tenant and s.at<=c.clock-interval '90 days';
 delete from audit a using company c where a.tenant=c.tenant and a.at<=c.clock-interval '90 days';
 update dc_job set state='dead',lease=null,lease_until=null
   where state='leased' and attempts=3 and lease_until<=now();
 insert into audit(tenant,actor,action,reason,at)
   select distinct j.tenant,'service','queue.overdue','Operations review required',c.clock
   from dc_job j join company c using(tenant) where j.state='dead' and j.created<=now()-interval '24 hours';
 delete from dc_job where state in ('done','cancelled') or (state='dead' and created<=now()-interval '24 hours');
end $$;
grant execute on function dc_worker_purge(uuid),dc_maintenance() to dc_worker;

-- On upgrade account for versions deactivated before the ledger existed.
insert into removal(tenant,version,triggered,due,cause,edition)
 select tenant,v.id,c.clock,c.clock+interval '5 minutes',coalesce(v.retirement,'revoked'),v.edition
 from procedure_version v join company c using(tenant) where not v.active;
select dc_maintenance();
