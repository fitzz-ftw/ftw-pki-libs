SELECT
    revocation_date,
	revocation_reason,
    serial_number
FROM not_valid_certificates
    WHERE 
-- 	    issuer_hash20 = '3a9f9b097f4bbdb9e819'
 	    issuer_hash20 = :ca_hash20
	AND
	    status = 'R'
    AND
	    strftime("%s", not_after)-strftime("%s","now") > 0
;
