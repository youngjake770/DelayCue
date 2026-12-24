create function dc_disable_memberships() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 delete from session_grant where tenant=new.tenant;
 update member set rev=rev+1 where tenant=new.tenant;
 update dc_job set state='cancelled',lease=null,lease_until=null
  where tenant=new.tenant and kind in ('index','timer') and state in ('leased','ready');
 insert into audit(tenant,actor,action,reason,rev)
 values(new.tenant,'service','company.access',case when new.enabled then 'restored' else 'disabled' end,new.epoch);
 return new;
end $$;
create trigger access_change after update of enabled on company
 for each row when (new.enabled is distinct from old.enabled) execute function dc_disable_memberships();
create function dc_revoke_grant() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 delete from session_grant where tenant=new.tenant and actor=new.actor;
 insert into audit(tenant,actor,action,reason,rev) values(new.tenant,'service','member.access','revision changed',new.rev);
 return new;
end $$;
create trigger revoke_grant after update of rev,role,active on member
 for each row when (new.rev is distinct from old.rev) execute function dc_revoke_grant();
create table runtime_error(
 tenant text references company, id uuid default gen_random_uuid(), at timestamptz default clock_timestamp(),
 primary key(tenant,id));
alter table runtime_error enable row level security;
alter table runtime_error force row level security;
create policy see_faults on runtime_error for select using(tenant=dc_tenant() and dc_role()='engineer');
create policy log_fault on runtime_error for insert with check(tenant=dc_tenant());
grant select,insert on runtime_error to dc_runtime;
-- A custom setting is not a grant. A worker must present the live, unguessable lease.
alter function dc_begin_job(uuid) rename to dc_bind_job;
revoke execute on function dc_bind_job(uuid) from dc_worker;
create function dc_begin_job(token uuid) returns table(kind text,ref uuid)
 language plpgsql security definer set search_path=pg_catalog,public as $$
begin
 perform set_config('dc.lease',token::text,true);
 return query select j.kind,j.ref from dc_bind_job(token) j;
end $$;
grant execute on function dc_begin_job(uuid) to dc_worker;
create or replace function dc_tenant() returns text language sql stable
security definer set search_path=pg_catalog,public as $$
select case when session_user='dc_worker' then
 (select j.tenant from dc_job j where lease::text=current_setting('dc.lease',true)
 and state='leased' and lease_until>clock_timestamp() and j.tenant=current_setting('dc.tenant',true)
 and dc_grant_valid(j)) else (select tenant from principal()) end $$;
