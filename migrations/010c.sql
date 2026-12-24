-- A clock tick can contain multiple closures. Never infer a link for old reviews.
alter table usage_event
    add column resolution_rev integer,
    add constraint resolution_review check (resolution_rev is null or kind = 'resolved'),
    add constraint reviewed_closure foreign key (tenant, case_id, resolution_rev)
        references incident_event (tenant, incident, rev);
