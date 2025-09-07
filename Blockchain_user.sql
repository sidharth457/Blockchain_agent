CREATE TABLE blocks (
    id SERIAL PRIMARY KEY,
    block_number BIGINT UNIQUE,
    timestamp TIMESTAMP,
    miner TEXT,
    transaction_count INT,
    summary TEXT
);

CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    block_number BIGINT REFERENCES blocks(block_number),
    tx_hash TEXT,
    from_address TEXT,
    to_address TEXT,
    value_eth NUMERIC
);
