SELECT * FROM valid_certificates
WHERE
	issuer_hash20 = :ca_hash20
ORDER BY
	not_after ASC
	;
