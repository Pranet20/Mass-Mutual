-- PostgreSQL, run with psql in autocommit mode after backup, outside a migration transaction.
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_travel_month ON fact_travel_tickets (substr(travel_date,6,2));
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_travel_unit ON fact_travel_tickets (lower(business_unit));
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_current_directory ON employee_master (is_current, employee_id, id);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_travel_feed ON fact_travel_tickets (travel_date DESC, ticket_id DESC);
