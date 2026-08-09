-- 移除已下线的 Bocha 搜索渠道及其运行数据。

UPDATE t_search_global_config
SET primary_engine = 'ANYSEARCH',
    updated_at = NOW()
WHERE UPPER(primary_engine) LIKE '%BOCHA%';

DELETE FROM t_channel_health
WHERE UPPER(service_code) LIKE '%BOCHA%'
   OR service_id IN (
       SELECT id
       FROM t_model_service
       WHERE service_group = 'SEARCH'
         AND UPPER(protocol) = 'BOCHA'
   );

DELETE FROM t_model_service
WHERE service_group = 'SEARCH'
  AND UPPER(protocol) = 'BOCHA';
