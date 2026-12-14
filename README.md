# Семестровый проект: База данных «Автосервис» (`project_autoservice`)

Учебный семестровый проект по проектированию и разработке реляционной базы данных для автоматизации учёта работы автосервиса.  
Реализована версия для **SQLite** и полный перенос на **PostgreSQL**, скрипты генерации данных и аналитики на **Python (`sqlite3`, `pandas`, `psycopg2`, `SQLAlchemy`)**, замеры производительности индексов (`EXPLAIN QUERY PLAN`), отчёт и презентация для защиты.

---

## Структура проекта

```text
project_autoservice/
├── data/                         # Сгенерированные CSV-файлы (по одному на таблицу)
│   ├── clients.csv               # 25 клиентов
│   ├── masters.csv               # 8 мастеров
│   ├── cars.csv                  # 32 автомобиля
│   ├── parts.csv                 # 15 позиций запчастей на складе
│   ├── works.csv                 # 55 заказ-нарядов (работ)
│   └── work_parts.csv            # 72 позиции использованных запчастей (M:N)
├── sql/                          # SQL-скрипты для SQLite
│   ├── schema.sql                # CREATE TABLE с PK, FK, NOT NULL, UNIQUE, CHECK, DEFAULT
│   ├── queries.sql               # 38 запросов (9 разделов: от WHERE до аналитических отчётов)
│   ├── indexes.sql               # 6 индексов с обоснованием
│   └── transactions.sql          # 2 атомарные транзакции (BEGIN / COMMIT / ROLLBACK)
├── python/                       # Python-скрипты для SQLite
│   ├── generate_data.py          # Воспроизводимая генерация CSV (seed=42)
│   ├── main.py                   # Создание БД, загрузка CSV, запросы, транзакции, pandas
│   └── benchmark_indexes.py      # Генерация 5000+ записей и замеры EXPLAIN QUERY PLAN
├── postgres/                     # Версия проекта для PostgreSQL (с комментариями отличий)
│   ├── schema.sql                # SERIAL, DATE, NUMERIC(10,2), VARCHAR, ON DELETE
│   ├── queries.sql               # 38 запросов (TO_CHAR, ILIKE, ::numeric)
│   ├── indexes.sql               # B-Tree + частичный индекс для активных работ
│   ├── transactions.sql          # FOR UPDATE (MVCC) + CTE RETURNING
│   └── main_pg.py                # Миграция и запуск в PostgreSQL (psycopg2 + SQLAlchemy)
├── report/                       # Документация и визуализация
│   ├── er_diagram.drawio         # Исходник ER-диаграммы для draw.io
│   ├── er_diagram.png            # Изображение ER-диаграммы
│   ├── benchmark_chart.png       # График замеров производительности индексов
│   ├── benchmark_results.json    # Сырые результаты замеров
│   ├── master_stats.csv          # Экспорт аналитики по мастерам из pandas
│   └── report.docx               # Полный отчёт по проекту
├── autoservice.db                # Готовая база данных SQLite
├── presentation.pdf              # Презентация для защиты проекта
└── README.md                     # Инструкция по запуску (этот файл)
```

---

## Архитектура базы данных (6 таблиц)

| Таблица | Назначение | Ключи и связи | Записей в CSV |
|---|---|---|---|
| `clients` | Клиенты автосервиса | `PK client_id`, `UQ phone`, `UQ email` | 25 |
| `masters` | Штат мастеров и специализации | `PK master_id`, `CHECK specialization` | 8 |
| `cars` | Автомобили клиентов | `PK car_id`, `FK client_id -> clients` (1:N), `UQ vin`, `UQ license_plate` | 32 |
| `parts` | Склад автозапчастей | `PK part_id`, `UQ article`, `CHECK stock_qty >= 0` | 15 |
| `works` | Заказ-наряды (выполняемые работы) | `PK work_id`, `FK car_id -> cars` (1:N), `FK master_id -> masters` (1:N) | 55 |
| `work_parts` | Использованные в работах запчасти | `PK work_part_id`, `FK work_id`, `FK part_id`, `UQ (work_id, part_id)` (**M:N**) | 72 |

---

## Зависимости

- **Python 3.10+**
- Для SQLite-версии:
  - `sqlite3`, `csv`, `os`, `random`, `time` — входят в стандартную библиотеку Python;
  - `pandas` — для выгрузки аналитических таблиц (`pd.read_sql`).
- Для PostgreSQL-версии (дополнительно):
  - `psycopg2-binary`
  - `sqlalchemy`

Установка зависимостей:

```bash
pip install pandas
# Дополнительно для запуска PostgreSQL-версии:
pip install psycopg2-binary sqlalchemy
```

---

## Порядок запуска (SQLite)

Выполните команды из корневой папки `project_autoservice/`:

### 1. Генерация данных в CSV

```bash
python python/generate_data.py
```

Результат: создаются (или обновляются) 6 файлов в папке `data/` с воспроизводимым `random.seed(42)`.

### 2. Создание БД, загрузка данных, запросы, транзакции и pandas

```bash
python python/main.py
```

Что произойдёт:
1. Создастся база данных `autoservice.db` с включёнными внешними ключами (`PRAGMA foreign_keys = ON`).
2. Применятся `sql/schema.sql` и `sql/indexes.sql`.
3. Все 6 CSV-файлов загрузятся через параметризованные `INSERT`.
4. Выполнятся все **38 запросов** из `sql/queries.sql`.
5. Продемонстрируются **2 атомарные транзакции** (успешный `COMMIT` и откат `ROLLBACK` при нехватке запчастей на складе и повторном завершении работы).
6. Выполнится аналитика через `pandas.read_sql()` и сохранится отчёт `report/master_stats.csv`.

### 3. Замер производительности индексов (5000+ записей)

```bash
python python/benchmark_indexes.py
```

Скрипт создаёт временную БД на **5 000 клиентов** и **5 000 заказ-нарядов**, проверяет `EXPLAIN QUERY PLAN` и сравнивает время выполнения запросов до и после создания индексов:
- `idx_clients_name` (поиск по ФИО, 5000 запросов): `SCAN clients` -> `SEARCH ... USING INDEX` (**ускорение ~11x**).
- `idx_works_car` (поиск работ по автомобилю, 5000 запросов): `SCAN works` -> `SEARCH ... USING INDEX` (**ускорение ~8.5x**).
- `idx_works_status_date` (составной индекс по статусу и дате, 2000 запросов): `SCAN works` -> `SEARCH ... USING INDEX` (**ускорение ~2.6x**).

---

## Запуск PostgreSQL-версии

Можно использовать локальный сервер PostgreSQL или облачную БД (например, [Neon](https://neon.tech)).

### Вариант 1: через Python (`postgres/main_pg.py`)

Задайте переменную окружения `DATABASE_URL` и запустите скрипт:

```powershell
# PowerShell (Windows)
$env:DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
python postgres/main_pg.py
```

```bash
# Bash (Linux / macOS / Google Colab)
export DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
python postgres/main_pg.py
```

### Вариант 2: вручную через `psql`

```bash
psql "$DATABASE_URL" -f postgres/schema.sql
psql "$DATABASE_URL" -f postgres/indexes.sql
# После загрузки CSV:
psql "$DATABASE_URL" -f postgres/queries.sql
psql "$DATABASE_URL" -f postgres/transactions.sql
```

---

## Ожидаемый результат

- Работающая база данных `autoservice.db` с соблюдением всех ограничений целостности (`PK`, `FK`, `NOT NULL`, `UNIQUE`, `CHECK`, `DEFAULT`).
- Безошибочное выполнение всех 38 запросов (фильтрация, сортировка, агрегация, `GROUP BY`, `HAVING`, `JOIN`, подзапросы, `UNION`/`EXCEPT`, финансовые отчёты).
- Наглядная работа транзакций (`COMMIT` / `ROLLBACK`) и подтверждённое ускорение запросов за счёт индексов.
- Готовые к сдаче и защите материалы: `report/report.docx`, `report/er_diagram.drawio`, `report/er_diagram.png`, `presentation.pdf`.
