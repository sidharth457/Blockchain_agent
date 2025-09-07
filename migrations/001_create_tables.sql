-- Migration: create blocks and transactions tables for BlockChain_Agent
-- Run: psql -h <host> -U <user> -d <db> -f migrations/001_create_tables.sql

BEGIN;

-- Blocks table: store summary information and top_transfers JSONB
CREATE TABLE IF NOT EXISTS blocks (
    block_number BIGINT PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE,
    miner TEXT,
    transaction_count INTEGER,
    summary TEXT,
    top_transfers JSONB
);

-- Transactions table: store basic tx info with value in ETH
CREATE TABLE IF NOT EXISTS transactions (
    id BIGSERIAL PRIMARY KEY,
    block_number BIGINT REFERENCES blocks(block_number) ON DELETE CASCADE,
    tx_hash TEXT UNIQUE,
    from_address TEXT,
    to_address TEXT,
    value_eth NUMERIC,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Helpful indexes
CREATE INDEX IF NOT EXISTS idx_transactions_block_number ON transactions(block_number);
CREATE INDEX IF NOT EXISTS idx_transactions_from_address ON transactions(from_address);
CREATE INDEX IF NOT EXISTS idx_transactions_to_address ON transactions(to_address);

COMMIT;
