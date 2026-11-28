-- Relevé d'intégrité GuildOps : à exécuter sur la base d'origine PUIS sur la copie restaurée,
-- et comparer les deux sorties (diff). Lecture seule. Une seule transaction REPEATABLE READ
-- pour que tous les chiffres décrivent le même instant.
--   docker compose exec -T db psql -U guildops -d guildops -X -q -A -t -f - < scripts/integrity.sql
-- Couvre aussi la progression des quêtes à étapes (quest_progress, docs/18) et la version du schéma.
-- Les empreintes portent sur des lignes triées : deux bases identiques donnent la même empreinte,
-- une seule ligne différente la change. Elles ne disent pas QUELLE ligne diffère.
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT 'players.count=' || count(*) FROM players;
SELECT 'players.quest.' || quest || '=' || count(*) FROM players GROUP BY quest ORDER BY quest;
SELECT 'inventory.rows=' || count(*) FROM inventory;
SELECT 'inventory.total.' || item_id || '=' || sum(quantity) FROM inventory GROUP BY item_id ORDER BY item_id;
SELECT 'interactions.count=' || count(*) FROM interactions;
SELECT 'quest_progress.count=' || count(*) FROM quest_progress;
SELECT 'quest_progress.' || quest_id || '.' || status || '.step' || step || '=' || count(*) FROM quest_progress GROUP BY quest_id, status, step ORDER BY quest_id, status, step;
SELECT 'schema_migrations=' || coalesce(string_agg(version, ',' ORDER BY version), '') FROM schema_migrations;
SELECT 'checksum.players=' || md5(coalesce(string_agg(id::text || ':' || name || ':' || token_hash || ':' || quest || ':' || created_at::text, '|' ORDER BY id), '')) FROM players;
SELECT 'checksum.inventory=' || md5(coalesce(string_agg(player_id::text || ':' || item_id || ':' || quantity, '|' ORDER BY player_id, item_id), '')) FROM inventory;
SELECT 'checksum.interactions=' || md5(coalesce(string_agg(player_id::text || ':' || request_key || ':' || signature || ':' || result::text, '|' ORDER BY player_id, request_key), '')) FROM interactions;
SELECT 'checksum.quest_progress=' || md5(coalesce(string_agg(player_id::text || ':' || quest_id || ':' || status || ':' || step || ':' || updated_at::text, '|' ORDER BY player_id, quest_id), '')) FROM quest_progress;
COMMIT;
