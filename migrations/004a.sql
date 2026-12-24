alter table shipment add column scans smallint not null default 0;
alter table shipment add column second_scan boolean not null default false;
alter table shipment add column checked_at timestamptz default '2026-06-16 19:35Z';
