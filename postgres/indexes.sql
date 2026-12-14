-- ============================================================
-- Семестровый проект: Автосервис (project_autoservice)
-- Файл: postgres/indexes.sql
-- Назначение: создание индексов в PostgreSQL
--
-- ОТЛИЧИЯ ОТ SQLite (sql/indexes.sql):
--   1. В PostgreSQL для анализа производительности используется
--      EXPLAIN ANALYZE (показывает реальное время, буферы и стоимость),
--      а не только EXPLAIN QUERY PLAN.
--   2. По умолчанию создаётся B-Tree индекс (USING btree), но PostgreSQL
--      также поддерживает GIN, GiST, Hash, BRIN и частичные индексы (WHERE).
--   3. Для больших баз в продакшене поддерживается CREATE INDEX CONCURRENTLY
--      (создание индекса без блокировки записи в таблицу).
-- ============================================================

-- 1. Поиск клиентов по ФИО
CREATE INDEX IF NOT EXISTS idx_clients_name
    ON clients (name);

-- 2. Индексы на внешние ключи (PostgreSQL, как и SQLite, не индексирует FK автоматически)
CREATE INDEX IF NOT EXISTS idx_cars_client
    ON cars (client_id);

CREATE INDEX IF NOT EXISTS idx_works_car
    ON works (car_id);

CREATE INDEX IF NOT EXISTS idx_works_master
    ON works (master_id);

-- 3. Составной индекс для аналитических выборок по статусу и дате работ
CREATE INDEX IF NOT EXISTS idx_works_status_date
    ON works (status, work_date);

-- 4. Индекс для ускорения аналитики использования запчастей
CREATE INDEX IF NOT EXISTS idx_work_parts_part
    ON work_parts (part_id);

-- 5. Частичный индекс (особенность PostgreSQL):
-- индексирует только активные (незавершённые) заказ-наряды, экономя место на диске.
CREATE INDEX IF NOT EXISTS idx_works_active_only
    ON works (work_date)
    WHERE status IN ('new', 'in_progress');

-- Пример проверки плана выполнения в PostgreSQL:
-- EXPLAIN ANALYZE SELECT * FROM clients WHERE name = 'Иванов Иван';
-- EXPLAIN ANALYZE SELECT * FROM works WHERE status = 'completed' AND work_date >= DATE '2026-06-01';
