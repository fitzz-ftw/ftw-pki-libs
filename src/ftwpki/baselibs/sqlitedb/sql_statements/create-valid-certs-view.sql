CREATE VIEW IF NOT EXISTS valid_certificates AS
SELECT
    _id,
    json_extract(payload_json, '$.issuer_hash20') AS issuer_hash20,
    json_extract(payload_json, '$.status') AS status,
    json_extract(payload_json, '$.revocation_date') AS revocation_date,
	json_extract(payload_json, '$.revocation_reason') AS revocation_reason,
    json_extract(payload_json, '$.not_after') AS not_after,
    json_extract(payload_json, '$.serial_number') AS serial_number,
    payload_json
FROM cert_index
    WHERE 
        status ='V'
    AND
	    strftime("%s", not_after)-strftime("%s","now") > 0
;
