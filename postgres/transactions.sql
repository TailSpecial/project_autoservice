-- ============================================================
-- Семестровый проект: Автосервис (project_autoservice)
-- Файл: postgres/transactions.sql
-- Назначение: примеры атомарных транзакций в PostgreSQL
--
-- ОТЛИЧИЯ ОТ SQLite (sql/transactions.sql):
--   1. Вместо last_insert_rowid() используется currval(pg_get_serial_sequence(...))
--      или конструкция INSERT ... RETURNING work_id (через CTE WITH ... AS).
--   2. Поддерживается SELECT ... FOR UPDATE — построчная блокировка (MVCC),
--      исключающая гонку потоков при одновременном списании одной запчасти
--      двумя мастерами (в SQLite блокируется весь файл БД).
-- ============================================================

-- ============================================================
-- Транзакция 1. Атомарное создание заказ-наряда и списание запчасти со склада.
-- Использование SELECT ... FOR UPDATE гарантирует защиту от race condition.
-- ============================================================

BEGIN;

-- Шаг 1. Блокируем строку нужной запчасти на время транзакции (построчная блокировка MVCC)
SELECT part_id, title, price, stock_qty
FROM parts
WHERE part_id = 1
FOR UPDATE;

-- Шаг 2 и 3. Создаём заказ-наряд и сразу привязываем запчасть через CTE + RETURNING
-- (ОТЛИЧИЕ ОТ SQLite: RETURNING в CTE вместо last_insert_rowid())
WITH new_work AS (
    INSERT INTO works (car_id, master_id, title, work_date, status, labor_cost, duration_hours, notes)
    VALUES (1, 1, 'Плановая замена моторного масла', DATE '2026-10-15', 'in_progress', 2000.00, 1.00, 'Плановое ТО')
    RETURNING work_id
)
INSERT INTO work_parts (work_id, part_id, quantity, unit_price)
SELECT nw.work_id, p.part_id, 1, p.price
FROM new_work nw
CROSS JOIN parts p
WHERE p.part_id = 1;

-- Шаг 4. Списываем остаток со склада (при остатке < 0 сработает CHECK (stock_qty >= 0))
UPDATE parts
SET stock_qty = stock_qty - 1
WHERE part_id = 1;

-- Шаг 5. Фиксация транзакции
COMMIT;

-- При ошибке на любом шаге выполняется:
-- ROLLBACK;


-- ============================================================
-- Транзакция 2. Завершение заказ-наряда и обновление пробега авто.
-- ============================================================

BEGIN;

-- Шаг 1. Переводим заказ-наряд в статус completed
UPDATE works
SET status = 'completed',
    notes  = 'Работы завершены, автомобиль выдан клиенту'
WHERE work_id = 1
  AND status IN ('new', 'in_progress');

-- Шаг 2. Обновляем пробег автомобиля
UPDATE cars
SET mileage = mileage + 150
WHERE car_id = (SELECT car_id FROM works WHERE work_id = 1);

COMMIT;
