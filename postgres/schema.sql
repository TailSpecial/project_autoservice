-- ============================================================
-- Семестровый проект: Автосервис (project_autoservice)
-- Файл: postgres/schema.sql
-- Назначение: создание таблиц базы данных в PostgreSQL
--
-- ОСНОВНЫЕ ОТЛИЧИЯ ОТ SQLite (sql/schema.sql):
--   1. INTEGER PRIMARY KEY -> SERIAL PRIMARY KEY (автоинкремент через SEQUENCE).
--   2. TEXT для дат -> строгий тип DATE (PostgreSQL валидирует корректность дат).
--   3. REAL для денег/часов -> точный тип NUMERIC(10, 2) / NUMERIC(5, 2),
--      исключающий погрешности двоичной арифметики с плавающей точкой.
--   4. TEXT для ограниченных строковых полей -> VARCHAR(N) (или TEXT).
--   5. Внешние ключи (FOREIGN KEY) работают по умолчанию — PRAGMA не требуется.
-- ============================================================

-- Удаление таблиц при повторном развёртывании (CASCADE учитывает зависимости FK)
DROP TABLE IF EXISTS work_parts CASCADE;
DROP TABLE IF EXISTS works      CASCADE;
DROP TABLE IF EXISTS cars       CASCADE;
DROP TABLE IF EXISTS parts      CASCADE;
DROP TABLE IF EXISTS masters    CASCADE;
DROP TABLE IF EXISTS clients    CASCADE;

-- ------------------------------------------------------------
-- Таблица 1. clients — клиенты автосервиса
-- ------------------------------------------------------------
CREATE TABLE clients (
    client_id     SERIAL PRIMARY KEY,              -- ОТЛИЧИЕ ОТ SQLite: SERIAL вместо INTEGER
    name          VARCHAR(150) NOT NULL,           -- ОТЛИЧИЕ ОТ SQLite: VARCHAR с ограничением длины
    phone         VARCHAR(25)  NOT NULL UNIQUE,
    email         VARCHAR(150) UNIQUE,
    registered_at DATE         NOT NULL            -- ОТЛИЧИЕ ОТ SQLite: строгий тип DATE вместо TEXT
);

-- ------------------------------------------------------------
-- Таблица 2. masters — мастера автосервиса
-- ------------------------------------------------------------
CREATE TABLE masters (
    master_id        SERIAL PRIMARY KEY,
    name             VARCHAR(150)   NOT NULL,
    specialization   VARCHAR(30)    NOT NULL CHECK (
                         specialization IN ('engine', 'chassis', 'electrics', 'body', 'diagnostics')
                     ),
    experience_years INTEGER        NOT NULL DEFAULT 1 CHECK (experience_years >= 0),
    hourly_rate      NUMERIC(10, 2) NOT NULL CHECK (hourly_rate > 0),  -- ОТЛИЧИЕ: NUMERIC вместо REAL
    hired_at         DATE           NOT NULL
);

-- ------------------------------------------------------------
-- Таблица 3. cars — автомобили клиентов (1:N от clients)
-- ------------------------------------------------------------
CREATE TABLE cars (
    car_id        SERIAL PRIMARY KEY,
    client_id     INTEGER     NOT NULL REFERENCES clients(client_id) ON DELETE RESTRICT,
    brand         VARCHAR(60) NOT NULL,
    model         VARCHAR(60) NOT NULL,
    year          INTEGER     NOT NULL CHECK (year BETWEEN 1990 AND 2026),
    vin           VARCHAR(17) NOT NULL UNIQUE,
    license_plate VARCHAR(15) NOT NULL UNIQUE,
    mileage       INTEGER     NOT NULL DEFAULT 0 CHECK (mileage >= 0)
);

-- ------------------------------------------------------------
-- Таблица 4. parts — склад автозапчастей
-- ------------------------------------------------------------
CREATE TABLE parts (
    part_id   SERIAL PRIMARY KEY,
    title     VARCHAR(200)   NOT NULL,
    article   VARCHAR(40)    NOT NULL UNIQUE,
    category  VARCHAR(30)    NOT NULL CHECK (
                  category IN ('engine', 'brakes', 'suspension', 'electrics', 'filters', 'fluids')
              ),
    price     NUMERIC(10, 2) NOT NULL CHECK (price >= 0),              -- ОТЛИЧИЕ: точный NUMERIC
    stock_qty INTEGER        NOT NULL DEFAULT 0 CHECK (stock_qty >= 0)
);

-- ------------------------------------------------------------
-- Таблица 5. works — заказ-наряды / работы (1:N от cars и masters)
-- ------------------------------------------------------------
CREATE TABLE works (
    work_id        SERIAL PRIMARY KEY,
    car_id         INTEGER        NOT NULL REFERENCES cars(car_id)       ON DELETE RESTRICT,
    master_id      INTEGER        NOT NULL REFERENCES masters(master_id) ON DELETE RESTRICT,
    title          VARCHAR(200)   NOT NULL,
    work_date      DATE           NOT NULL,                            -- ОТЛИЧИЕ: DATE вместо TEXT
    status         VARCHAR(20)    NOT NULL DEFAULT 'new' CHECK (
                       status IN ('new', 'in_progress', 'completed', 'cancelled')
                   ),
    labor_cost     NUMERIC(10, 2) NOT NULL CHECK (labor_cost >= 0),
    duration_hours NUMERIC(5, 2)  NOT NULL CHECK (duration_hours > 0),
    notes          TEXT
);

-- ------------------------------------------------------------
-- Таблица 6. work_parts — использованные запчасти в работах (M:N)
-- ------------------------------------------------------------
CREATE TABLE work_parts (
    work_part_id SERIAL PRIMARY KEY,
    work_id      INTEGER        NOT NULL REFERENCES works(work_id) ON DELETE CASCADE,
    part_id      INTEGER        NOT NULL REFERENCES parts(part_id) ON DELETE RESTRICT,
    quantity     INTEGER        NOT NULL DEFAULT 1 CHECK (quantity > 0),
    unit_price   NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    UNIQUE (work_id, part_id)
);
