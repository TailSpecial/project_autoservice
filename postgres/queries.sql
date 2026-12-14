-- ============================================================
-- Семестровый проект: Автосервис (project_autoservice)
-- Файл: postgres/queries.sql
-- Назначение: аналитические и операционные запросы для PostgreSQL
--
-- ОСНОВНЫЕ ОТЛИЧИЯ ОТ SQLite (sql/queries.sql):
--   1. strftime('%d.%m.%Y', col) -> TO_CHAR(col, 'DD.MM.YYYY').
--   2. strftime('%Y-%m', col)    -> TO_CHAR(col, 'YYYY-MM').
--   3. ROUND(double_precision, 2) в PostgreSQL требует приведения к NUMERIC:
--      ROUND(AVG(...)::numeric, 2) (у NUMERIC уже поддерживается ROUND(val, n)).
--   4. Подзапросы в FROM в PostgreSQL ОБЯЗАНЫ иметь псевдоним (AS ...).
--   5. Сравнение поля типа DATE со строкой '2026-07-01' выполняется как DATE
--      (PostgreSQL автоматически приводит литерал ISO к DATE).
-- ============================================================


-- ============================================================
-- 1. Фильтрация и сортировка
-- ============================================================

-- 1.1. Запчасти стоимостью от 1500 до 8000 руб., отсортированные по цене.
SELECT part_id, title, category, price, stock_qty
FROM parts
WHERE price BETWEEN 1500 AND 8000
ORDER BY price;


-- 1.2. Клиенты с указанным email, зарегистрированные в первой половине 2026 года.
-- ОТЛИЧИЕ ОТ SQLite: TO_CHAR вместо strftime
SELECT client_id,
       name,
       phone,
       email,
       TO_CHAR(registered_at, 'DD.MM.YYYY') AS registered_at_ru
FROM clients
WHERE email IS NOT NULL
  AND registered_at BETWEEN DATE '2026-01-01' AND DATE '2026-06-30'
ORDER BY registered_at;


-- 1.3. Мастера специализаций engine или electrics, топ-3 по часовой ставке.
SELECT name, specialization, experience_years, hourly_rate
FROM masters
WHERE specialization IN ('engine', 'electrics')
ORDER BY hourly_rate DESC
LIMIT 3;


-- 1.4. Клиенты, у которых в фамилии есть «ов» или «ев».
-- ОТЛИЧИЕ ОТ SQLite: в PostgreSQL LIKE чувствителен к регистру (для регистронезависимого есть ILIKE)
SELECT client_id, name, phone
FROM clients
WHERE name ILIKE '%ов%'
   OR name ILIKE '%ев%'
ORDER BY name;


-- ============================================================
-- 2. Агрегаты по всей таблице
-- ============================================================

-- 2.1. Общее количество клиентов в базе.
SELECT COUNT(*) AS total_clients
FROM clients;


-- 2.2. Количество клиентов с заполненным email.
SELECT COUNT(email) AS clients_with_email
FROM clients;


-- 2.3. Средняя, минимальная и максимальная стоимость работы (без запчастей).
SELECT ROUND(AVG(labor_cost)::numeric, 2) AS avg_labor_cost,
       MIN(labor_cost)                    AS min_labor_cost,
       MAX(labor_cost)                    AS max_labor_cost
FROM works;


-- 2.4. Общая выручка за выполненные работы (статус completed).
SELECT COUNT(*)                           AS completed_works,
       ROUND(SUM(labor_cost)::numeric, 2) AS total_labor_revenue
FROM works
WHERE status = 'completed';


-- ============================================================
-- 3. GROUP BY: агрегаты по группам
-- ============================================================

-- 3.1. Количество автомобилей по каждой марке.
SELECT brand,
       COUNT(*) AS car_count
FROM cars
GROUP BY brand
ORDER BY car_count DESC, brand;


-- 3.2. Средний пробег автомобилей по маркам.
SELECT brand,
       ROUND(AVG(mileage)::numeric, 0) AS avg_mileage
FROM cars
GROUP BY brand
ORDER BY avg_mileage DESC;


-- 3.3. Количество заказ-нарядов по статусам и суммарная стоимость работ.
SELECT status,
       COUNT(*)                           AS total_works,
       ROUND(SUM(labor_cost)::numeric, 2) AS total_cost
FROM works
GROUP BY status
ORDER BY total_works DESC;


-- 3.4. Средняя цена и суммарный остаток запчастей по категориям.
SELECT category,
       ROUND(AVG(price)::numeric, 2) AS avg_price,
       SUM(stock_qty)                AS total_in_stock
FROM parts
GROUP BY category
ORDER BY avg_price DESC;


-- ============================================================
-- 4. HAVING: фильтрация групп
-- ============================================================

-- 4.1. Мастера (по master_id), выполнившие более 6 заказ-нарядов.
SELECT master_id,
       COUNT(*) AS total_works
FROM works
GROUP BY master_id
HAVING COUNT(*) > 6
ORDER BY total_works DESC;


-- 4.2. Категории запчастей со средней ценой выше 3000 руб.
SELECT category,
       ROUND(AVG(price)::numeric, 2) AS avg_price
FROM parts
GROUP BY category
HAVING AVG(price) > 3000
ORDER BY avg_price DESC;


-- 4.3. Автомобили (по car_id), побывавшие в сервисе более 2 раз.
SELECT car_id,
       COUNT(*) AS visits
FROM works
GROUP BY car_id
HAVING COUNT(*) > 2
ORDER BY visits DESC;


-- ============================================================
-- 5. Комбинирование WHERE + GROUP BY + HAVING + ORDER BY + LIMIT
-- ============================================================

-- 5.1. Мастера, у которых более 3 завершённых заказ-нарядов.
SELECT master_id,
       COUNT(*)                           AS completed_count,
       ROUND(SUM(labor_cost)::numeric, 2) AS total_revenue
FROM works
WHERE status = 'completed'
GROUP BY master_id
HAVING COUNT(*) > 3
ORDER BY total_revenue DESC;


-- 5.2. Категории запчастей, где средняя цена позиций в наличии выше 2000 руб.
SELECT category,
       COUNT(*)                      AS items_available,
       ROUND(AVG(price)::numeric, 2) AS avg_price
FROM parts
WHERE stock_qty > 0
GROUP BY category
HAVING AVG(price) > 2000
ORDER BY avg_price DESC;


-- 5.3. Активные месяцы первого полугодия 2026 года, где было более 4 заказ-нарядов.
-- ОТЛИЧИЕ ОТ SQLite: TO_CHAR(work_date, 'YYYY-MM') вместо strftime('%Y-%m', work_date)
SELECT TO_CHAR(work_date, 'YYYY-MM') AS month,
       COUNT(*)                      AS works_count
FROM works
WHERE work_date < DATE '2026-07-01'
GROUP BY TO_CHAR(work_date, 'YYYY-MM')
HAVING COUNT(*) > 4
ORDER BY month;


-- 5.4. Топ-3 мастера по количеству завершённых работ.
SELECT master_id,
       COUNT(*) AS completed_works
FROM works
WHERE status = 'completed'
GROUP BY master_id
ORDER BY completed_works DESC
LIMIT 3;


-- ============================================================
-- 6. JOIN: соединение таблиц
-- ============================================================

-- 6.1. Клиенты и их автомобили (INNER JOIN).
SELECT cl.name, ca.brand, ca.model, ca.year, ca.license_plate
FROM clients cl
JOIN cars ca ON ca.client_id = cl.client_id
ORDER BY cl.name, ca.year DESC;


-- 6.2. Заказ-наряды с именами мастеров и датой в формате ДД.ММ.ГГГГ.
-- ОТЛИЧИЕ ОТ SQLite: TO_CHAR вместо strftime
SELECT w.work_id,
       m.name                              AS master_name,
       w.title                             AS work_title,
       w.status,
       TO_CHAR(w.work_date, 'DD.MM.YYYY')  AS work_date_ru,
       w.labor_cost
FROM works w
JOIN masters m ON m.master_id = w.master_id
ORDER BY w.work_date DESC;


-- 6.3. Три таблицы: клиент + автомобиль + выполненная работа.
SELECT cl.name                      AS client_name,
       ca.brand || ' ' || ca.model  AS car_info,
       w.title                      AS work_title,
       w.status,
       w.labor_cost
FROM works w
JOIN cars ca    ON ca.car_id    = w.car_id
JOIN clients cl ON cl.client_id = ca.client_id
ORDER BY cl.name, w.work_date DESC;


-- 6.4. Четыре таблицы: заказ-наряд, автомобиль и использованные запчасти (связь M:N).
SELECT w.work_id,
       ca.brand || ' ' || ca.model                      AS car_info,
       w.title                                          AS work_title,
       p.title                                          AS part_title,
       wp.quantity,
       wp.unit_price,
       ROUND((wp.quantity * wp.unit_price)::numeric, 2) AS part_total
FROM work_parts wp
JOIN works w ON w.work_id = wp.work_id
JOIN cars ca ON ca.car_id = w.car_id
JOIN parts p ON p.part_id = wp.part_id
ORDER BY w.work_id, p.title;


-- 6.5. Все клиенты и их автомобили, включая клиентов без машин (LEFT JOIN).
SELECT cl.client_id, cl.name, ca.brand, ca.model
FROM clients cl
LEFT JOIN cars ca ON ca.client_id = cl.client_id
ORDER BY cl.client_id;


-- 6.6. Клиенты, у которых ещё нет ни одного автомобиля в базе (LEFT JOIN + IS NULL).
SELECT cl.client_id, cl.name, cl.phone
FROM clients cl
LEFT JOIN cars ca ON ca.client_id = cl.client_id
WHERE ca.car_id IS NULL
ORDER BY cl.client_id;


-- 6.7. Мастера: количество работ и суммарная выручка (LEFT JOIN + GROUP BY).
SELECT m.name,
       m.specialization,
       COUNT(w.work_id)                                     AS total_works,
       ROUND(COALESCE(SUM(w.labor_cost), 0)::numeric, 2)    AS total_labor_revenue
FROM masters m
LEFT JOIN works w ON w.master_id = m.master_id
GROUP BY m.master_id, m.name, m.specialization
ORDER BY total_labor_revenue DESC;


-- ============================================================
-- 7. Подзапросы
-- ============================================================

-- 7.1. Клиенты, чьи автомобили обслуживались у мастера специализации 'engine' (WHERE IN).
SELECT name, phone
FROM clients
WHERE client_id IN (
    SELECT ca.client_id
    FROM cars ca
    JOIN works w   ON w.car_id    = ca.car_id
    JOIN masters m ON m.master_id = w.master_id
    WHERE m.specialization = 'engine'
)
ORDER BY name;


-- 7.2. Автомобили, у которых есть хотя бы один завершённый заказ-наряд (WHERE IN).
SELECT brand, model, license_plate
FROM cars
WHERE car_id IN (
    SELECT car_id FROM works WHERE status = 'completed'
)
ORDER BY brand, model;


-- 7.3. Запчасти, которые ещё ни разу не использовались в заказ-нарядах (NOT IN).
SELECT part_id, title, article, stock_qty
FROM parts
WHERE part_id NOT IN (
    SELECT DISTINCT part_id FROM work_parts
)
ORDER BY part_id;


-- 7.4. Средняя стоимость работ по наиболее загруженным мастерам (> 6 работ) — подзапрос в FROM.
-- ОТЛИЧИЕ ОТ SQLite: в PostgreSQL псевдоним AS busy_masters обязателен
SELECT ROUND(AVG(avg_cost)::numeric, 2) AS overall_avg_cost
FROM (
    SELECT master_id, AVG(labor_cost) AS avg_cost
    FROM works
    GROUP BY master_id
    HAVING COUNT(*) > 6
) AS busy_masters;


-- 7.5. Мастера, выполнившие хотя бы одну работу дороже 8000 руб. (EXISTS).
SELECT m.name, m.specialization
FROM masters m
WHERE EXISTS (
    SELECT 1
    FROM works w
    WHERE w.master_id = m.master_id
      AND w.labor_cost > 8000
)
ORDER BY m.name;


-- 7.6. Автомобили, которые ещё ни разу не обслуживались в сервисе (NOT EXISTS).
SELECT ca.car_id, ca.brand, ca.model, ca.license_plate
FROM cars ca
WHERE NOT EXISTS (
    SELECT 1 FROM works w WHERE w.car_id = ca.car_id
)
ORDER BY ca.car_id;


-- ============================================================
-- 8. Операции над множествами
-- ============================================================

-- 8.1. Заказ-наряды со статусом completed или использующие запчасти (UNION).
SELECT work_id FROM works WHERE status = 'completed'
UNION
SELECT work_id FROM work_parts
ORDER BY work_id;


-- 8.2. То же объединение с сохранением дубликатов (UNION ALL).
SELECT work_id FROM works WHERE status = 'completed'
UNION ALL
SELECT work_id FROM work_parts;


-- 8.3. Заказ-наряды, выполненные без использования запчастей со склада (EXCEPT).
SELECT work_id FROM works
EXCEPT
SELECT work_id FROM work_parts
ORDER BY work_id;


-- ============================================================
-- 9. Аналитические отчёты
-- ============================================================

-- 9.1. Полная стоимость каждого завершённого заказ-наряда (работа + запчасти).
SELECT w.work_id,
       cl.name                                                                       AS client_name,
       ca.brand || ' ' || ca.model                                                   AS car_info,
       w.title                                                                       AS work_title,
       w.labor_cost,
       ROUND(COALESCE(SUM(wp.quantity * wp.unit_price), 0)::numeric, 2)              AS parts_cost,
       ROUND((w.labor_cost + COALESCE(SUM(wp.quantity * wp.unit_price), 0))::numeric, 2) AS total_bill
FROM works w
JOIN cars ca            ON ca.car_id    = w.car_id
JOIN clients cl         ON cl.client_id = ca.client_id
LEFT JOIN work_parts wp ON wp.work_id   = w.work_id
WHERE w.status = 'completed'
GROUP BY w.work_id, cl.name, ca.brand, ca.model, w.title, w.labor_cost
ORDER BY total_bill DESC;


-- 9.2. Топ-5 клиентов по суммарным расходам в автосервисе (работы + запчасти).
SELECT cl.name                                                                           AS client_name,
       COUNT(DISTINCT w.work_id)                                                         AS visits_count,
       ROUND(SUM(w.labor_cost)::numeric, 2)                                              AS labor_total,
       ROUND(COALESCE(SUM(wp_sum.parts_cost), 0)::numeric, 2)                            AS parts_total,
       ROUND((SUM(w.labor_cost) + COALESCE(SUM(wp_sum.parts_cost), 0))::numeric, 2)      AS grand_total
FROM clients cl
JOIN cars ca ON ca.client_id = cl.client_id
JOIN works w ON w.car_id     = ca.car_id
LEFT JOIN (
    SELECT work_id, SUM(quantity * unit_price) AS parts_cost
    FROM work_parts
    GROUP BY work_id
) AS wp_sum ON wp_sum.work_id = w.work_id
WHERE w.status = 'completed'
GROUP BY cl.client_id, cl.name
ORDER BY grand_total DESC
LIMIT 5;


-- 9.3. Рейтинг популярности запчастей: сколько раз установлены и на какую сумму.
SELECT p.title,
       p.category,
       COUNT(wp.work_part_id)                                AS times_used,
       SUM(wp.quantity)                                      AS total_qty_used,
       ROUND(SUM(wp.quantity * wp.unit_price)::numeric, 2)   AS total_parts_revenue
FROM parts p
JOIN work_parts wp ON wp.part_id = p.part_id
GROUP BY p.part_id, p.title, p.category
HAVING SUM(wp.quantity) >= 3
ORDER BY total_parts_revenue DESC;
