-- Approved lexical retrieval remains usable on hosts with no vector package.
do $$
begin
 if exists(select from pg_available_extension_versions where name='vector' and version='0.8.7') then
   create extension if not exists vector version '0.8.7';
   if (select extversion from pg_extension where extname='vector') <> '0.8.7' then
      alter extension vector update to '0.8.7';
   end if;
   if not exists(select from pg_extension where extname='vector' and extversion='0.8.7'
      and pg_get_userbyid(extowner) not in ('dc_worker','dc_runtime')) then
      raise exception 'Unexpected vector capability';
   end if;
 end if;
end $$;

-- Storage: each step has stable ordinal and digest. Text remains on its parent.
create table embedding_generation(
 tenant text references company, generation int check(generation between 1 and 1000),
 revision text not null, dimension int check(dimension in (384,192)),
 preprocessing text not null, active bool not null default false,
 primary key(tenant,generation), unique(tenant,generation,dimension)
);
create unique index active_space on embedding_generation(tenant) where active;
create table procedure_chunk(
 tenant text default dc_tenant(), version uuid, ordinal smallint check(ordinal between 1 and 8),
 digest text not null, total smallint not null check(total between ordinal and 8),
 primary key(tenant,version,ordinal),unique(tenant,version,ordinal,digest),
 foreign key(tenant,version) references procedure_version on delete cascade
);
alter table embedding_generation enable row level security;
alter table embedding_generation force row level security;
alter table procedure_chunk enable row level security;
alter table procedure_chunk force row level security;
create policy generation_scope on embedding_generation using(
 tenant=dc_tenant() and (dc_role() in ('engineer','worker') or
 (active and dc_role() in ('employee','lead')))) with check(false);
create policy chunks_scope on procedure_chunk using(
 tenant=dc_tenant() and exists(select from procedure_version p where p.id=version and p.tenant=procedure_chunk.tenant))
 with check(tenant=dc_tenant() and dc_role()='worker' and
 exists(select from procedure_version p where p.id=version and p.tenant=procedure_chunk.tenant));
grant select on embedding_generation,procedure_chunk to dc_runtime,dc_worker;
grant insert on procedure_chunk to dc_worker;

do $$
declare d integer; tbl text;
begin
 if not exists(select from pg_extension where extname='vector' and extversion='0.8.7') then return; end if;
 grant execute on function cosine_distance(vector,vector),vector_norm(vector),
     vector_in(cstring,oid,integer),vector_out(vector),vector(vector,integer,boolean) to dc_runtime,dc_worker;
 foreach d in array array[384,192] loop
   tbl:=case when d=384 then 'chunk_embedding' else 'chunk_embedding_192' end;
   execute format('create table %I(
    tenant text default dc_tenant(), version uuid, ordinal smallint, digest text not null,
    generation integer, dimension int not null default %s check(dimension=%s),
    embedding vector(%s) not null check(abs(vector_norm(embedding)-1)<0.001),
    ready bool not null default true,
    primary key(tenant,version,ordinal,generation),
    foreign key(tenant,version,ordinal,digest) references procedure_chunk(tenant,version,ordinal,digest) on delete cascade,
    foreign key(tenant,generation,dimension) references embedding_generation(tenant,generation,dimension) on delete cascade)',
    tbl,d,d,d);
   execute format('alter table %I enable row level security',tbl);
   execute format('alter table %I force row level security',tbl);
   execute format('create policy embedding_scope on %1$I using (
     tenant=dc_tenant() and exists(select from procedure_version p where p.tenant=%1$I.tenant and p.id=%1$I.version)
      and exists(select from embedding_generation g where (g.tenant,g.generation)=(%1$I.tenant,%1$I.generation)))
     with check(tenant=dc_tenant() and dc_role()=''worker'' and
       exists(select from procedure_version p where p.tenant=%1$I.tenant and p.id=%1$I.version))',tbl);
   execute format('grant select on %I to dc_runtime,dc_worker',tbl);
   execute format('grant insert on %I to dc_worker',tbl);
 end loop;
end $$;

create function dc_drop_chunks() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 delete from procedure_chunk where tenant=new.tenant and version=new.id;
 return new;
end $$;
create trigger erase_chunks after update of active on procedure_version
 for each row when (not new.active) execute function dc_drop_chunks();

-- Re-read and lock the parent only after inference. A concurrent revoke wins.
create function dc_index_commit(vid uuid) returns bool language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
 perform 1 from procedure_version p join company b using(tenant)
 where p.tenant=dc_tenant() and p.id=vid and p.active and p.effective<=b.clock and p.expires>b.clock
 for share of p,b nowait;
 return found;
end $$;

create function dc_build_space(g int,model text,d int,prep text) returns void language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare p record; t text:=dc_tenant();
begin
 if t is null or (dc_role()='worker' and (g<>1 or d<>384))
    or dc_role() not in ('worker','engineer') then raise insufficient_privilege; end if;
 insert into embedding_generation values(t,g,model,d,prep,g=1)
 on conflict(tenant,generation) do nothing;
 if dc_role()='engineer' then
   select * into p from principal();
   insert into dc_job(tenant,kind,ref,actor,grant_rev,granted_role)
     select t,'index',v.id,p.actor,p.rev,p.role from procedure_version v
     where v.tenant=t and v.active and p.clock>=v.effective and p.clock<v.expires
   on conflict(tenant,kind,ref) do update set actor=p.actor,grant_rev=p.rev,granted_role=p.role,
     state='ready',attempts=0,available=now() where dc_job.state<>'leased';
 end if;
end $$;

create function dc_switch_space(g int,model text,epoch_seen int) returns bool language plpgsql
 security definer set search_path=pg_catalog,public as $$
declare t text:=dc_tenant(); d integer; valid bool; tbl text;
begin
 if dc_role() is distinct from 'engineer' then raise insufficient_privilege; end if;
 perform 1 from company where tenant=t and epoch=epoch_seen for update;
 if not found then return false; end if;
 select dimension into d from embedding_generation where tenant=t and generation=g and revision=model;
 if not found then return false; end if;
 tbl:=case when d=384 then 'chunk_embedding' else 'chunk_embedding_192' end;
 execute format('select bool_and(n=total and n>0) from (
   select v.id,count(e.ordinal) n,coalesce(max(k.total),0) total
   from procedure_version v join company b using(tenant)
   left join procedure_chunk k on (k.tenant,k.version)=(v.tenant,v.id)
   left join %I e on (k.tenant,k.version,k.ordinal)=(e.tenant,e.version,e.ordinal)
      and e.generation=$2 and e.ready
   where v.tenant=$1 and v.active and b.clock>=v.effective and b.clock<v.expires
   group by v.id) coverage',tbl) into valid using t,g;
 if valid is not true then return false; end if;
 update embedding_generation set active=false where tenant=t and active;
 update embedding_generation set active=true where tenant=t and generation=g;
 update company set epoch=epoch+1 where tenant=t;
 return true;
end $$;
grant execute on function dc_index_commit(uuid) to dc_worker;
grant execute on function dc_build_space(int,text,int,text) to dc_worker,dc_runtime;
grant execute on function dc_switch_space(int,text,int) to dc_runtime;
