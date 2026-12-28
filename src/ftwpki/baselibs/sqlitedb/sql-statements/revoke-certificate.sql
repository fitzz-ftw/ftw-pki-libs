UPDATE 
	cert_index
	SET payload_json = 
		json_replace(
			json_replace(
				json_replace(payload_json,
					'$.status', 
					'R')
				, '$.revocation_date', 
--				'2026-12-27T14:49:38+00:00')
 				:now_date)
			, '$.revocation_reason',
--			'unknown')
 			:revoke_reason)
			
WHERE
 	_id = :id
--	_id = '5385457222163944438426851851104247007964333485543a9f9b097f4bbdb9e8191798323462.068744'
RETURNING
    _id, json_extract(payload_json,'$.status') as status
	;
