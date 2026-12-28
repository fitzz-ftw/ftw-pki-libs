-- Insert document using only payload_json.
INSERT INTO cert_index (_id, payload_json)
VALUES (:id, :payload_json)
RETURNING _id;

