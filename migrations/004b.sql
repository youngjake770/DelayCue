-- The grant, case and its employee are part of the identity of a private chat.
alter table session_grant add unique(tenant,actor,id);
alter table company add column chat_idle_minutes int not null default 30
    check(chat_idle_minutes between 1 and 30);
create table conversation(
    tenant text,
    id uuid default gen_random_uuid(),
    actor text not null,
    session_id text not null,
    case_id uuid not null,
    last_use timestamptz not null,
    primary key(tenant,id),
    foreign key(tenant,actor,session_id) references session_grant(tenant,actor,id) on delete cascade,
    foreign key(tenant,case_id) references incident(tenant,id) on delete cascade,
    unique(tenant,actor,session_id,case_id)
);
create table turns(
    tenant text,
    conversation_id uuid,
    ordinal bigint generated always as identity,
    at timestamptz not null,
    action text not null check(action in ('ask','checked','failed')),
    question text not null check(length(question) between 1 and 144 and question ~ '^[a-z ]+$'),
    primary key(tenant,conversation_id,ordinal),
    foreign key(tenant,conversation_id) references conversation(tenant,id) on delete cascade
);
alter table conversation enable row level security;
alter table conversation force row level security;
alter table turns enable row level security;
alter table turns force row level security;

-- The incident subquery is itself authorized by the incident policies.
create policy private_chat on conversation
    using (tenant=dc_tenant() and actor=dc_actor() and dc_role() in ('employee','lead')
        and session_id=sha256(convert_to(current_setting('dc.session',true),'UTF8'))::text
        and exists(select 1 from incident i where (i.tenant,i.id)=(conversation.tenant,conversation.case_id)))
    with check (tenant=dc_tenant() and actor=dc_actor() and dc_role() in ('employee','lead')
        and session_id=sha256(convert_to(current_setting('dc.session',true),'UTF8'))::text
        and exists(select 1 from incident i where (i.tenant,i.id)=(conversation.tenant,conversation.case_id))
        and last_use=(select clock from company));
create policy private_turns on turns
    using (tenant=dc_tenant() and exists(select 1 from conversation c
           where (c.tenant,c.id)=(turns.tenant,turns.conversation_id)))
    with check (tenant=dc_tenant() and exists(select 1 from conversation c
           where (c.tenant,c.id)=(turns.tenant,turns.conversation_id)) and at=(select clock from company));
grant select,insert,delete,update(last_use) on conversation to dc_runtime;
grant select,insert,delete on turns to dc_runtime;

-- A clock tick must erase even inactive sessions. Clock rewind cannot resurrect a chat.
create function dc_expire_chat() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
    delete from conversation where tenant=new.tenant
      and (last_use + make_interval(mins=>new.chat_idle_minutes)<=new.clock or new.clock<old.clock);
    return new;
end $$;
create trigger chat_sweep after update of clock,chat_idle_minutes on company
    for each row execute function dc_expire_chat();

create function dc_erase_private_chat() returns trigger language plpgsql
 security definer set search_path=pg_catalog,public as $$
begin
    delete from conversation where (tenant,actor)=(old.tenant,old.actor);
    return new;
end $$;
create trigger erase_private_chat after update on member for each row
    when (new.rev is distinct from old.rev) execute function dc_erase_private_chat();
