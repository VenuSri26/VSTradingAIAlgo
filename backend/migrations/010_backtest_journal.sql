CREATE TABLE IF NOT EXISTS backtest_journal (
    run_key TEXT NOT NULL,
    session_date TEXT NOT NULL,
    event_time TEXT NOT NULL,
    row_json TEXT NOT NULL,
    PRIMARY KEY (run_key, session_date)
);
CREATE INDEX IF NOT EXISTS idx_backtest_journal_event ON backtest_journal(event_time DESC);
