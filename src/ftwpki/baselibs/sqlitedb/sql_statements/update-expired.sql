UPDATE 
    cert_index
SET
    payload_json = json_replace(payload_json, '$.status', 'E')
WHERE
    json_extract(payload_json, '$.status') != 'E'
AND 
    unixepoch(json_extract(payload_json, '$.not_after')) <= unixepoch('now')
;
