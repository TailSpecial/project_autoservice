-- ============================================================
-- Семестровый проект: Автосервис (project_autoservice)
-- Файл: sql/schema.sql
-- Назначение: создание таблиц базы данных SQLite
--
-- ВАЖНО: все даты хранятся в формате ISO: YYYY-MM-DD.
-- Для вывода в формате ДД.ММ.ГГГГ используется strftime('%d.%m.%Y', col).
-- Для работы внешних ключей в SQLite требуется PRAGMA foreign_keys = ON.
-- ============================================================

-- ------------------------------------------------------------
-- Таблица 1. clients — клиенты автосервиса
-- ------------------------------------------------------------
CREATE TABLE clients (
    client_id     INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    phone         TEXT NOT NULL UNIQUE,
    email         TEXT UNIQUE,
    registered_at TEXT NOT NULL     -- YYYY-MM-DD
);

-- ------------------------------------------------------------
-- Таблица 2. masters — мастера автосервиса
-- ------------------------------------------------------------
CREATE TABLE masters (
    master_id        INTEGER PRIMARY KEY,
    name             TEXT NOT NULL,
    specialization   TEXT NOT NULL CHECK (
                         specialization IN ('engine', 'chassis', 'electrics', 'body', 'diagnostics')
                     ),
    experience_years INTEGER NOT NULL DEFAULT 1 CHECK (experience_years >= 0),
    hourly_rate      REAL NOT NULL CHECK (hourly_rate > 0),
    hired_at         TEXT NOT NULL     -- YYYY-MM-DD
);

-- ------------------------------------------------------------
-- Таблица 3. cars — автомобили клиентов (1:N от clients)
-- ------------------------------------------------------------
CREATE TABLE cars (
    car_id        INTEGER PRIMARY KEY,
    client_id     INTEGER NOT NULL,
    brand         TEXT NOT NULL,
    model         TEXT NOT NULL,
    year          INTEGER NOT NULL CHECK (year BETWEEN 1990 AND 2026),
    vin           TEXT NOT NULL UNIQUE,
    license_plate TEXT NOT NULL UNIQUE,
    mileage       INTEGER NOT NULL DEFAULT 0 CHECK (mileage >= 0),
    FOREIGN KEY (client_id) REFERENCES clients(client_id)
);

-- ------------------------------------------------------------
-- Таблица 4. parts — склад автозапчастей
-- ------------------------------------------------------------
CREATE TABLE parts (
    part_id   INTEGER PRIMARY KEY,
    title     TEXT NOT NULL,
    article   TEXT NOT NULL UNIQUE,
    category  TEXT NOT NULL CHECK (
                  category IN ('engine', 'brakes', 'suspension', 'electrics', 'filters', 'fluids')
              ),
    price     REAL NOT NULL CHECK (price >= 0),
    stock_qty INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0)
);

-- ------------------------------------------------------------
-- Таблица 5. works — заказ-наряды / работы (1:N от cars и masters)
-- ------------------------------------------------------------
CREATE TABLE works (
    work_id        INTEGER PRIMARY KEY,
    car_id         INTEGER NOT NULL,
    master_id      INTEGER NOT NULL,
    title          TEXT NOT NULL,
    work_date      TEXT NOT NULL,     -- YYYY-MM-DD
    status         TEXT NOT NULL DEFAULT 'new' CHECK (
                       status IN ('new', 'in_progress', 'completed', 'cancelled')
                   ),
    labor_cost     REAL NOT NULL CHECK (labor_cost >= 0),
    duration_hours REAL NOT NULL CHECK (duration_hours > 0),
    notes          TEXT,
    FOREIGN KEY (car_id)    REFERENCES cars(car_id),
    FOREIGN KEY (master_id) REFERENCES masters(master_id)
);

-- ------------------------------------------------------------
-- Таблица 6. work_parts — использованные запчасти в работах
-- Реализует связь M:N между таблицами works и parts
-- ------------------------------------------------------------
CREATE TABLE work_parts (
    work_part_id INTEGER PRIMARY KEY,
    work_id      INTEGER NOT NULL,
    part_id      INTEGER NOT NULL,
    quantity     INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    unit_price   REAL NOT NULL CHECK (unit_price >= 0),
    FOREIGN KEY (work_id) REFERENCES works(work_id),
    FOREIGN KEY (part_id) REFERENCES parts(part_id),
    UNIQUE (work_id, part_id)
);
