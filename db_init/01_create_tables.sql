-- Cryptocurrency OHLC Data Database Schema
-- Auto-executed on PostgreSQL container initialization

-- Top coins metadata
CREATE TABLE IF NOT EXISTS top_coins (
    coin_id VARCHAR(50) PRIMARY KEY,
    symbol VARCHAR(10) NOT NULL,
    name VARCHAR(100) NOT NULL,
    market_cap_rank INTEGER,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- OHLC price data with composite primary key to prevent duplicates
CREATE TABLE IF NOT EXISTS ohlc_data (
    coin_id VARCHAR(50) NOT NULL,
    timestamp BIGINT NOT NULL,
    datetime TIMESTAMP NOT NULL,
    open DECIMAL(20, 8) NOT NULL,
    high DECIMAL(20, 8) NOT NULL,
    low DECIMAL(20, 8) NOT NULL,
    close DECIMAL(20, 8) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (coin_id, timestamp),
    FOREIGN KEY (coin_id) REFERENCES top_coins(coin_id) ON DELETE CASCADE
);

-- Indexes for efficient date range queries
CREATE INDEX IF NOT EXISTS idx_ohlc_datetime ON ohlc_data(coin_id, datetime);
CREATE INDEX IF NOT EXISTS idx_ohlc_timestamp ON ohlc_data(timestamp);
CREATE INDEX IF NOT EXISTS idx_ohlc_coin_id ON ohlc_data(coin_id);

-- Data fetch log to track API calls and avoid duplicates
CREATE TABLE IF NOT EXISTS fetch_log (
    id SERIAL PRIMARY KEY,
    coin_id VARCHAR(50),
    start_date DATE,
    end_date DATE,
    records_fetched INTEGER,
    api_calls_made INTEGER,
    fetch_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (coin_id) REFERENCES top_coins(coin_id) ON DELETE SET NULL
);

-- Index for fetch log queries
CREATE INDEX IF NOT EXISTS idx_fetch_log_coin ON fetch_log(coin_id);
CREATE INDEX IF NOT EXISTS idx_fetch_log_timestamp ON fetch_log(fetch_timestamp DESC);

-- Optional: View for quick data stats
CREATE OR REPLACE VIEW data_coverage AS
SELECT
    c.coin_id,
    c.symbol,
    c.name,
    c.market_cap_rank,
    COUNT(o.timestamp) as total_records,
    MIN(o.datetime) as earliest_date,
    MAX(o.datetime) as latest_date,
    EXTRACT(DAY FROM (MAX(o.datetime) - MIN(o.datetime))) as days_covered
FROM top_coins c
LEFT JOIN ohlc_data o ON c.coin_id = o.coin_id
GROUP BY c.coin_id, c.symbol, c.name, c.market_cap_rank
ORDER BY c.market_cap_rank;
