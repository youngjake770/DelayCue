-- Authoritative shipment flags for scoped policy and incomplete evidence.
alter table shipment add column service_issue text not null default 'scan';
