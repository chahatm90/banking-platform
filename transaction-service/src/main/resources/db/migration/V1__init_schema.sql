
CREATE TABLE IF NOT EXISTS transactions (
    id                BIGSERIAL PRIMARY KEY,
    reference_number  VARCHAR(50)    NOT NULL UNIQUE,
    transaction_type  VARCHAR(20)    NOT NULL,
    source_account_id BIGINT,
    target_account_id BIGINT,
    amount            NUMERIC(19,4)  NOT NULL,
    status            VARCHAR(20)    NOT NULL DEFAULT 'COMPLETED',
    description       VARCHAR(500),
    created_at        TIMESTAMP      NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_transactions_source ON transactions(source_account_id);
CREATE INDEX idx_transactions_target ON transactions(target_account_id);
CREATE INDEX idx_transactions_type   ON transactions(transaction_type);
CREATE INDEX idx_transactions_date   ON transactions(created_at);
