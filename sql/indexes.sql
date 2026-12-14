-- ============================================================
-- Семестровый проект: Автосервис (project_autoservice)
-- Файл: sql/indexes.sql
-- Назначение: создание индексов для ускорения частых запросов
-- ============================================================

-- 1. Поиск клиентов по ФИО (на phone и email индексы уже созданы автоматически из-за UNIQUE).
-- Ускоряет поиск карточки клиента при обращении на ресепшен.
CREATE INDEX IF NOT EXISTS idx_clients_name
    ON clients(name);

-- 2. Индексы на внешние ключи для ускорения соединений (JOIN).
-- SQLite не создаёт индексы на FOREIGN KEY автоматически.
CREATE INDEX IF NOT EXISTS idx_cars_client
    ON cars(client_id);

CREATE INDEX IF NOT EXISTS idx_works_car
    ON works(car_id);

CREATE INDEX IF NOT EXISTS idx_works_master
    ON works(master_id);

-- 3. Составной индекс для фильтрации заказ-нарядов по статусу и дате.
-- Используется в аналитических отчётах за период (WHERE status = 'completed' AND work_date ...).
CREATE INDEX IF NOT EXISTS idx_works_status_date
    ON works(status, work_date);

-- 4. Индекс для быстрого поиска использования конкретной запчасти в работах (JOIN work_parts -> parts).
-- (На work_id уже работает левый префикс автоматического индекса UNIQUE(work_id, part_id)).
CREATE INDEX IF NOT EXISTS idx_work_parts_part
    ON work_parts(part_id);
