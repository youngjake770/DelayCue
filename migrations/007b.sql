create function queue_stats() returns table(age integer,retries bigint,dead bigint)
language sql security definer set search_path=pg_catalog,public as $$
 select coalesce(extract(epoch from now()-min(created) filter(where state in ('ready','leased'))),0)::int,
 coalesce(sum(greatest(attempts-1,0)),0),count(*) filter(where state='dead')
 from dc_job where tenant=dc_tenant() and dc_role()='engineer'
$$;
grant execute on function queue_stats() to dc_runtime;
alter table company add column vector_enabled boolean not null default true;
create function vector_availability(enabled bool) returns void language plpgsql security definer set search_path=pg_catalog,public as $$
begin
 if dc_role() is distinct from 'engineer' then raise insufficient_privilege; end if;
 update company set vector_enabled=$1, epoch=epoch+1 where tenant=dc_tenant() and vector_enabled<>$1;
end $$;
grant execute on function vector_availability(bool) to dc_runtime;
