CREATE TABLE historical_leads (
    lead_id TEXT PRIMARY KEY NOT NULL CHECK(length(trim(lead_id)) > 0),
    created_date TEXT NOT NULL,
    industry TEXT NOT NULL,
    company_size TEXT NOT NULL,
    enquiry_type TEXT NOT NULL,
    response_time_hours REAL NOT NULL CHECK(response_time_hours >= 0),
    rfq_count INTEGER NOT NULL CHECK(rfq_count >= 0 AND typeof(rfq_count) = 'integer'),
    website_visits INTEGER NOT NULL CHECK(website_visits >= 0 AND typeof(website_visits) = 'integer'),
    converted INTEGER NOT NULL CHECK(converted IN (0, 1))
);
CREATE TABLE new_leads (
    lead_id TEXT PRIMARY KEY NOT NULL CHECK(length(trim(lead_id)) > 0),
    industry TEXT NOT NULL,
    company_size TEXT NOT NULL,
    enquiry_type TEXT NOT NULL,
    response_time_hours REAL NOT NULL CHECK(response_time_hours >= 0),
    rfq_count INTEGER NOT NULL CHECK(rfq_count >= 0 AND typeof(rfq_count) = 'integer'),
    website_visits INTEGER NOT NULL CHECK(website_visits >= 0 AND typeof(website_visits) = 'integer')
);
CREATE INDEX idx_historical_date ON historical_leads(created_date);
CREATE VIEW training_leads AS
    SELECT * FROM historical_leads WHERE created_date < '2026-08-01';
CREATE VIEW validation_leads AS
    SELECT * FROM historical_leads WHERE created_date >= '2026-08-01'
    AND created_date < '2026-10-01';
CREATE VIEW test_leads AS
    SELECT * FROM historical_leads WHERE created_date >= '2026-10-01';
