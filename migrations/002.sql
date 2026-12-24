create table company(
 tenant text primary key check(tenant in ('a','b')), company text not null,site text not null,
 clock timestamptz not null default '2026-06-16 19:35Z',sync_at timestamptz not null default '2026-06-16 19:35Z',
 epoch int not null default 1, enabled boolean not null default true
);
insert into company (tenant,company,site) values('a','Harbor Goods','Newark'),('b','Pine Supply','Allentown');
create table member(tenant text references company,actor text,name text not null,role text not null check(role in ('lead','employee','engineer','auditor')),active bool not null default true,rev int not null default 1,primary key(tenant,actor),unique(actor));
insert into member(tenant,actor,name,role)
 select tenant,tenant||'-'||code,n,r from company cross join (values ('lead','Maya Chen','lead'),('amy','Amy Kim','employee'),('ben','Ben Reed','employee'),('eng','Ian Cole','engineer'),('audit','Jo Blake','auditor'))v(code,n,r);
create table session_grant(tenant text,actor text,rev int,id text primary key,csrf text not null,expires timestamptz default now()+interval '2 hours',foreign key(tenant,actor) references member on delete cascade);
create table quota(tenant text,actor text,minute timestamptz,n int,primary key(tenant,actor),foreign key(tenant,actor) references member on delete cascade);
create table audit(tenant text references company,id uuid default gen_random_uuid(),actor text not null,action text not null,reason text not null,rev int,at timestamptz default clock_timestamp(),primary key(tenant,id));
create table shipment(tenant text references company,id uuid default gen_random_uuid(), number text not null, carrier text default 'Arrow', parcels int default 1 check(parcels between 1 and 8),primary key(tenant,id),unique(tenant,number));
insert into shipment(tenant,number) select tenant,'4821' from company;
create function principal() returns table (tenant text, actor text, role text, name text, company text,site text,clock timestamptz,sync_at timestamptz,csrf text,rev int,epoch int)
language sql stable security definer set search_path=pg_catalog,public as $$
 select m.tenant,m.actor,m.role,m.name,b.company,b.site,b.clock,b.sync_at,g.csrf,m.rev,b.epoch
 from session_grant g join member m using(tenant,actor,rev) join company b using(tenant)
 where g.id=sha256(convert_to(current_setting('dc.session',true),'UTF8'))::text and m.active and b.enabled and g.expires>clock_timestamp()
$$;
create function dc_tenant() returns text language sql stable security definer set search_path=pg_catalog,public as $$
select case when session_user='dc_worker' then (select tenant from company where tenant=current_setting('dc.tenant',true) and enabled) else (select tenant from principal()) end $$;
create function dc_actor() returns text language sql stable as $$select case when session_user='dc_worker' then 'service' else (select actor from principal()) end$$;
create function dc_role() returns text language sql stable as $$select case when session_user='dc_worker' then 'worker' else (select role from principal()) end$$;
create function admit(who text,token text,nonce text) returns bool language plpgsql security definer set search_path=pg_catalog,public as $$
declare m member; used int;
begin
 select * into m from member where actor=who and active;
 if not found then return false; end if;
 insert into quota values(m.tenant,m.actor,date_trunc('minute',now()),1)
 on conflict(tenant,actor) do update set n=case when quota.minute=excluded.minute then quota.n+1 else 1 end,minute=excluded.minute returning n into used;
 if used>180 then return false;end if;
 if token is not null then
 insert into session_grant(tenant,actor,rev,id,csrf) values(m.tenant,m.actor,m.rev,sha256(convert_to(token,'UTF8'))::text,nonce);
 delete from session_grant where expires<now();
 end if;
 return true;
end $$;
create function end_session() returns void language sql security definer set search_path=pg_catalog,public as $$
 delete from session_grant where id=sha256(convert_to(current_setting('dc.session',true),'UTF8'))::text $$;
grant execute on function principal(),dc_tenant(),dc_role(),dc_actor() to dc_runtime,dc_worker;
grant execute on function admit(text,text,text),end_session() to dc_runtime;
do $$declare t text;
begin
 foreach t in array array['company','member','session_grant','quota','audit','shipment'] loop
 execute format('alter table %I enable row level security',t);
 execute format('alter table %I force row level security',t);
 end loop;
end$$;
create policy own_company on company using(tenant=dc_tenant()) with check(tenant=dc_tenant() and dc_role()='lead');
create policy own_member on member using(tenant=dc_tenant() and (actor=dc_actor() or dc_role()='lead')) with check(false);
create policy own_shipment on shipment using(tenant=dc_tenant() and dc_role() in ('employee','lead','engineer','worker')) with check(false);
create policy read_audit on audit for select using(tenant=dc_tenant() and dc_role() in ('engineer','auditor'));
create policy log_event on audit for insert with check(tenant=dc_tenant() and actor=dc_actor());
grant select on company,member,audit,shipment to dc_runtime;
grant select on company,shipment to dc_worker;
grant insert on audit to dc_runtime,dc_worker;
create function grant_change() returns trigger language plpgsql as $$
begin
 if (new.active,new.role) is distinct from (old.active,old.role) then new.rev:=old.rev+1; end if;
 return new;
end $$;
create trigger member_change before update on member for each row execute function grant_change();
