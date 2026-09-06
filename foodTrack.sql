CREATE TABLE IF NOT EXISTS foods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    calories INTEGER NOT NULL,
    protein REAL NOT NULL,
    carbs REAL NOT NULL,
    fat REAL NOT NULL,
    fiber REAL NOT NULL,
    sugar REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY CHECK(id = 1)
    calories_goal INTEGER NOT NULL,
    protein_goal REAL NOT NULL,
    carbs_goal REAL NOT NULL,
    fat_goal REAL NOT NULL,
    fiber_goal REAL NOT NULL,
    sugar_goal REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    food_id INTEGER NOT NULL,
    quantity REAL DEFAULT 1,
    log_date DATE NOT NULL,
    FOREIGN KEY(food_id) REFERENCES foods(id)
);