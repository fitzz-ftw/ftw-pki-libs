-- Create the certificate index table.
CREATE TABLE IF NOT EXISTS cert_index (
    _id TEXT PRIMARY KEY,
    net_synced BOOLEAN NOT NULL  DEFAULT false,
    payload_json TEXT NOT NULL
);






