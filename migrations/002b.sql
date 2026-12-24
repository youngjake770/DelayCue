-- One opaque target per tenant and operation. Resource handlers validate the
-- target and its current scope again. No runtime role can browse the outbox.
create table dc_job(
 tenant text, kind text check(kind in ('timer','index','purge')), ref uuid,
 actor text not null, grant_rev int not null, granted_role text not null,
 state text not null default 'ready' check(state in ('ready','leased','done','cancelled','dead')),
 attempts smallint not null default 0 check(attempts between 0 and 3),
 lease uuid unique, lease_until timestamptz,
 created timestamptz not null default now(), available timestamptz not null default now(),
 primary key(tenant,kind,ref), foreign key(tenant,actor) references member,
 check ((state='leased')=(lease is not null and lease_until is not null))
);
alter table dc_job enable row level security;
alter table dc_job force row level security;
create policy job_scope on dc_job using(tenant=dc_tenant() and dc_role()='worker')
 with check(tenant=dc_tenant() and dc_role()='worker');
create index due_jobs on dc_job(available,created) where state='ready';

create function dc_enqueue(op text, item uuid) returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare p record;
begin
 select * into p from principal();
 if not found or not (
    (op='index' and p.role='engineer') or
    (op='timer' and p.role in ('employee','lead')) or
    (op='purge' and p.role in ('employee','lead','engineer'))
 ) then raise insufficient_privilege; end if;
 insert into dc_job(tenant,kind,ref,actor,grant_rev,granted_role)
 values(p.tenant,op,item,p.actor,p.rev,p.role) on conflict do nothing;
end $$;

create function dc_claim(ops text[]) returns uuid language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare token uuid;
begin
 update dc_job set state='dead',lease=null,lease_until=null
 where state='leased' and attempts=3 and lease_until<=now();
 with candidate as (
   select tenant,kind,ref from dc_job
   where kind=any(ops) and attempts<3 and
     ((state='ready' and available<=now()) or (state='leased' and lease_until<=now()))
   order by created,tenant,kind,ref limit 1 for update skip locked
 )
 update dc_job j set state='leased',attempts=attempts+1,lease=gen_random_uuid(),
   lease_until=now()+interval '90 seconds'
 from candidate c where (j.tenant,j.kind,j.ref)=(c.tenant,c.kind,c.ref)
 returning j.lease into token;
 return token;
end $$;

create function dc_grant_valid(job dc_job) returns boolean language sql
 security definer set search_path=pg_catalog,public as $$
 select exists(select 1 from member m join company b using(tenant)
   where m.tenant=job.tenant and m.actor=job.actor and m.rev=job.grant_rev
   and m.role=job.granted_role and m.active and b.enabled)
$$;

create function dc_begin_job(token uuid) returns table(kind text,ref uuid) language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare job dc_job;
begin
 select * into job from dc_job where lease=token and lease_until>clock_timestamp() for update;
 if not found then return; end if;
 if not dc_grant_valid(job) then
   update dc_job set state='cancelled',lease=null,lease_until=null where lease=token;
   return;
 end if;
 perform set_config('dc.tenant',job.tenant,true);
 perform set_config('dc.job_actor',job.actor,true);
 return query select job.kind,job.ref;
end $$;

create function dc_finish_job(token uuid,ok boolean) returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare job dc_job;
begin
 select * into job from dc_job where lease=token and lease_until>clock_timestamp()
   and tenant=dc_tenant() for update;
 if not found or not dc_grant_valid(job) then raise insufficient_privilege; end if;
 update dc_job set state=case when ok then 'done' when attempts=3 then 'dead' else 'ready' end,
   lease=null,lease_until=null,available=now()+interval '2 seconds'*attempts where lease=token;
end $$;
grant execute on function dc_enqueue(text,uuid) to dc_runtime;
grant execute on function dc_claim(text[]),dc_begin_job(uuid),dc_finish_job(uuid,boolean) to dc_worker;
