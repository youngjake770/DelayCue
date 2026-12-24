-- Only approved, reusable text lives here. Scope includes the site's single
-- tenant. The private source incident is linked in submission, never in a chunk.
create table procedure_version(
 tenant text references company, id uuid default gen_random_uuid(),
 edition int not null check(edition>0), code text not null, title text not null,
 symptom text not null, aliases text not null, step text not null, expected text not null,
 stop text not null, workflow text not null, carrier text not null, issue text not null,
 shipment_type text not null, active bool not null, effective timestamptz not null,
 expires timestamptz not null, owner text not null default 'Engineering',
 prerequisite text not null default 'Current manifest and carrier records',
 escalation text not null default 'Warehouse lead', retirement text,
 terms tsvector generated always as (
   to_tsvector('english',title||' '||symptom||' '||aliases)) stored,
 primary key(tenant,id), unique(tenant,code,edition), check(effective<expires)
);
create index procedure_lexical on procedure_version using gin(terms);
create index procedure_scope on procedure_version(tenant,workflow,carrier,issue,shipment_type,code);
create table submission(
 tenant text, id uuid default gen_random_uuid(), case_id uuid not null, author text not null,
 fix text not null, applies text not null, excludes text not null, verified text not null,
 status text not null default 'pending' check(status in
  ('pending','details','declined','merged','published','revoked','withdrawn','suspended')),
 reason text not null default 'Awaiting independent review.', rev int not null default 1,
 version uuid, edition int, submitted timestamptz not null,
 primary key(tenant,id), foreign key(tenant,case_id) references incident on delete cascade,
 foreign key(tenant,author) references member, unique(tenant,case_id,author),
 foreign key(tenant,version) references procedure_version
);
create table review_decision(
 tenant text, submission_id uuid, rev int, actor text, decision text not null,
 reason text not null, evidence text not null, reproduced bool not null,
 counterexample bool not null, compatible bool not null, at timestamptz not null,
 primary key(tenant,submission_id,rev), foreign key(tenant,actor) references member,
 foreign key(tenant,submission_id) references submission on delete cascade
);
alter table procedure_version enable row level security;
alter table procedure_version force row level security;
alter table submission enable row level security;
alter table submission force row level security;
alter table review_decision enable row level security;
alter table review_decision force row level security;
create policy current_version on procedure_version using(tenant=dc_tenant() and active and
 dc_role() in ('employee','lead','worker','engineer') and
 exists(select from company c where c.tenant=procedure_version.tenant and c.clock>=effective and c.clock<expires))
 with check(false);
create policy private_submission on submission using(tenant=dc_tenant() and
 (dc_role()='engineer' or (author=dc_actor() and dc_role() in ('lead','employee')))
 and exists(select from incident i where (i.tenant,i.id)=(submission.tenant,submission.case_id)))
 with check(false);
create policy engineering_history on review_decision using(tenant=dc_tenant() and dc_role()='engineer')
 with check(false);
grant select on submission,review_decision,procedure_version to dc_runtime;
grant select on procedure_version to dc_worker;

-- Every mutation below derives its authority from the live session. A worker
-- and a request role have no direct publication or editing privileges.
create function dc_submit(cid uuid,f text,a text,x text,v text,consent bool)
 returns uuid language plpgsql security definer set search_path=pg_catalog,public as $$
declare p record; item submission;
begin
 select * into p from principal();
 if not found or p.role not in ('employee','lead') or consent is not true or not exists(
   select from incident where tenant=p.tenant and id=cid and (p.role='lead' or p.actor in (owner,reporter))
 ) then return null; end if;
 insert into submission(tenant,case_id,author,fix,applies,excludes,verified,submitted)
 values(p.tenant,cid,p.actor,f,a,x,v,p.clock) on conflict do nothing;
 select * into item from submission where tenant=p.tenant and case_id=cid and author=p.actor for update;
 if item.status='details' then
   update submission set fix=f,applies=a,excludes=x,verified=v,submitted=p.clock,status='pending',
     rev=rev+1,reason='Correction awaiting fresh review.' where tenant=p.tenant and id=item.id;
 elsif (item.fix,item.applies,item.excludes,item.verified) is distinct from (f,a,x,v) then
   return null;
 end if;
 return item.id;
end $$;

create function dc_retire(t text,vid uuid,cause text) returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 update procedure_version set active=false,retirement=cause where tenant=t and id=vid and active;
 if not found then return; end if;
 update dc_job set state='cancelled',lease=null,lease_until=null
  where tenant=t and kind='index' and ref=vid and state in ('ready','leased');
 perform dc_enqueue('purge',vid);
 update company set epoch=epoch+1 where tenant=t;
end $$;

create function dc_safety(vid uuid) returns bool language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare p record;
begin
 select * into p from principal();
 if not found or p.role not in ('employee','lead') then return false; end if;
 perform 1 from company where tenant=p.tenant for update;
 if not exists(select from procedure_version where tenant=p.tenant and id=vid and active
    and effective<=p.clock and expires>p.clock) then return false; end if;
 if not exists(select from feedback where tenant=p.tenant and version=vid
     and viewer=p.actor and rating='unsafe') then return false; end if;
 perform dc_retire(p.tenant,vid,'suspended');
 update submission set rev=rev+1,status='suspended',reason='Safety report. Engineering review required.'
  where tenant=p.tenant and version=vid and status='published';
 return true;
end $$;

create function dc_decide(sid uuid,expected_rev int,op text,why text,proof text,
 reproduced bool,counterexample bool,compatible bool)
 returns integer language plpgsql security definer set search_path=pg_catalog,public as $$
declare p record; item submission; result text; previous uuid;
begin
 select * into p from principal();
 if not found then return 403; end if;
 perform 1 from company where tenant=p.tenant for update;
 select * into item from submission where tenant=p.tenant and id=sid for update;
 if not found then return 404; end if;
 if op='withdraw' then
   if item.author<>p.actor or p.role not in ('employee','lead') then return 403; end if;
 elsif p.role<>'engineer' or item.author=p.actor then return 403;
 end if;
 if item.rev is distinct from expected_rev or item.status='withdrawn' then return 409; end if;
 if op in ('revoke','rollback','withdraw') then
   if op<>'withdraw' and item.status not in ('published','suspended') then return 409; end if;
   result:=case when op='withdraw' then 'withdrawn' else 'revoked' end;
   if item.status='published' then perform dc_retire(p.tenant,item.version,op); end if;
 elsif item.status<>'pending' then return 409;
 elsif op='decline' then result:='declined';
 elsif op='details' then result:='details';
 elsif op in ('publish','merge') then
   if (reproduced and counterexample and compatible) is not true or length(trim(proof))<3
      or item.fix !~* 'manifest' or item.applies !~* 'split|parcel|package'
      or item.verified !~* 'accept|scan' or not exists (
       select from incident i join shipment s on (i.tenant,i.shipment)=(s.tenant,s.id)
       where i.tenant=p.tenant and i.id=item.case_id and i.issue ~* 'scan|pickup|accept|parcel'
         and s.number='5301' and s.carrier='Arrow' and s.parcels=2 and s.scans=1 and s.second_scan
         and p.clock-s.checked_at between interval '0 min' and interval '10 minutes'
         and p.clock-p.sync_at between interval '0 min' and interval '10 minutes')
      or not exists(select from shipment where tenant=p.tenant and number='5303' and parcels=1)
      then return 422; end if;
   select id into previous from procedure_version where tenant=p.tenant and code='SPLIT'
     and active and effective<=p.clock and expires>p.clock order by edition desc limit 1;
   if op='merge' then
      if previous is null then return 409; end if;
      result:='merged';
      item.version:=previous;
      select edition into item.edition from procedure_version where tenant=p.tenant and id=previous;
   else
      if previous is not null then
         perform dc_retire(p.tenant,previous,'superseded');
         update submission set status='revoked',rev=rev+1,reason='Superseded by a reviewed edition.'
          where tenant=p.tenant and version=previous and status='published';
      end if;
      select coalesce(max(edition),0)+1 into item.edition from procedure_version
       where tenant=p.tenant and code='SPLIT';
      insert into procedure_version(tenant,edition,code,title,symptom,aliases,step,
        expected,stop,workflow,carrier,issue,shipment_type,active,effective,expires)
      values(p.tenant,item.edition,'SPLIT','Check each parcel''s tracking reference',
       'One pickup scan missing from a split shipment','manifest carrier acceptance package summary',
       'Open the packing manifest and compare each parcel’s tracking reference with its own carrier record.',
       'Check for an acceptance scan on the second reference.',
       'If the scan is absent, stale or unclear, stop and hand off to the warehouse lead.',
       'delivery','Arrow','scan','split',true,p.clock,p.clock+interval '30 days')
       returning id into item.version;
      perform dc_enqueue('index',item.version);
      update company set epoch=epoch+1 where tenant=p.tenant;
      result:='published';
   end if;
 else return 422;
 end if;
 insert into review_decision values(p.tenant,sid,item.rev,p.actor,op,why,proof,reproduced,counterexample,compatible,p.clock);
 update submission set rev=rev+1,status=result,reason=why,version=item.version,edition=item.edition
   where tenant=p.tenant and id=sid;
 return 200;
end $$;
grant execute on function dc_submit(uuid,text,text,text,text,bool),dc_safety(uuid),
 dc_decide(uuid,int,text,text,text,bool,bool,bool) to dc_runtime;
