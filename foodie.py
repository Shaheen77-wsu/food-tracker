from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime, timedelta, date

app = Flask(__name__)

def init_database():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS locked_days (
            log_date DATE PRIMARY KEY
        )
    """)
    
    try:
        cursor.execute("""
            ALTER TABLE daily_log
            ADD COLUMN order_position INTEGER DEFAULT 0
        """)
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()


init_database()


@app.route("/", methods=["GET", "POST"])
def home():

    selected_date = request.args.get(
        "date",
        date.today().isoformat()
    )

    current_date = datetime.strptime(
        selected_date,
        "%Y-%m-%d"
    ).date()

    previous_date = current_date - timedelta(days=1)
    next_date = current_date + timedelta(days=1)

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 1
        FROM locked_days
        WHERE log_date = ?
    """, (selected_date,))

    day_locked = cursor.fetchone() is not None


    # -------------------------
    # LOAD GOALS
    # -------------------------

    cursor.execute("""
        SELECT
            calories_goal,
            protein_goal,
            carbs_goal,
            fat_goal,
            fiber_goal,
            sugar_goal
        FROM goals
        WHERE id = 1
    """)

    goals = cursor.fetchone()

    if goals is None:
        conn.close()
        return redirect("/settings")

    CALORIE_GOAL = float(goals[0])
    PROTEIN_GOAL = float(goals[1])
    CARB_GOAL = float(goals[2])
    FAT_GOAL = float(goals[3])
    FIBER_GOAL = float(goals[4])
    SUGAR_GOAL = float(goals[5])

        # -------------------------
    # ADD FOOD
    # -------------------------

    if request.method == "POST":

        food_id = request.form["food_id"]
        quantity = request.form["quantity"]
        log_date = request.form["log_date"]

        # Check if this day is locked
        cursor.execute("""
            SELECT 1
            FROM locked_days
            WHERE log_date = ?
        """, (log_date,))

        day_is_locked = cursor.fetchone() is not None

        # Don't allow food to be added to a locked day
        if day_is_locked:
            conn.close()
            return redirect(f"/?date={log_date}")

        cursor.execute("""
            SELECT COALESCE(MAX(order_position), 0)
            FROM daily_log
            WHERE log_date = ?
        """, (log_date,))

        next_position = cursor.fetchone()[0] + 1

        cursor.execute("""
            INSERT INTO daily_log
            (food_id, quantity, log_date, order_position)
            VALUES (?, ?, ?, ?)
        """,
        (
            food_id,
            quantity,
            log_date,
            next_position
        ))

        conn.commit()

        conn.close()

        return redirect(f"/?date={log_date}")

    # -------------------------
    # GET DAILY FOOD
    # -------------------------

    cursor.execute("""
        SELECT
            daily_log.id,
            foods.name,
            foods.calories,
            foods.fat,
            foods.carbs,
            foods.fiber,
            foods.sugar,
            foods.protein,
            daily_log.quantity
        FROM daily_log
        JOIN foods
            ON foods.id = daily_log.food_id
        WHERE daily_log.log_date = ?
        ORDER BY daily_log.order_position
    """,
    (selected_date,))

    today_foods = cursor.fetchall()

    total_calories = 0
    total_fat = 0
    total_carbs = 0
    total_fiber = 0
    total_sugar = 0
    total_protein = 0

    for food in today_foods:

        total_calories += food[2] * food[8]
        total_fat += food[3] * food[8]
        total_carbs += food[4] * food[8]
        total_fiber += food[5] * food[8]
        total_sugar += food[6] * food[8]
        total_protein += food[7] * food[8]

    remaining_calories = round(CALORIE_GOAL - total_calories, 1)
    remaining_fat = round(FAT_GOAL - total_fat, 1)
    remaining_carbs = round(CARB_GOAL - total_carbs, 1)
    remaining_fiber = round(FIBER_GOAL - total_fiber, 1)
    remaining_sugar = round(SUGAR_GOAL - total_sugar, 1)
    remaining_protein = round(PROTEIN_GOAL - total_protein, 1)

    # -------------------------
    # MONTHLY AVERAGES
    # -------------------------

    selected_month = selected_date[:7]  # Example: "2026-08"
    print("Selected date:", selected_date)
    print("Selected month:", selected_month)

    cursor.execute("""
        SELECT
            daily_log.log_date,
            SUM(foods.calories * daily_log.quantity),
            SUM(foods.fat * daily_log.quantity),
            SUM(foods.carbs * daily_log.quantity),
            SUM(foods.fiber * daily_log.quantity),
            SUM(foods.sugar * daily_log.quantity),
            SUM(foods.protein * daily_log.quantity)
        FROM daily_log
        JOIN foods
            ON foods.id = daily_log.food_id
        WHERE strftime('%Y-%m', daily_log.log_date) = ?
        GROUP BY daily_log.log_date
    """, (selected_month,))

    monthly_days = cursor.fetchall()

    if monthly_days:

        days_logged = len(monthly_days)

        avg_calories = round(sum(day[1] for day in monthly_days) / days_logged, 1)
        avg_fat = round(sum(day[2] for day in monthly_days) / days_logged, 1)
        avg_carbs = round(sum(day[3] for day in monthly_days) / days_logged, 1)
        avg_fiber = round(sum(day[4] for day in monthly_days) / days_logged, 1)
        avg_sugar = round(sum(day[5] for day in monthly_days) / days_logged, 1)
        avg_protein = round(sum(day[6] for day in monthly_days) / days_logged, 1)

    else:

        days_logged = 0

        avg_calories = 0
        avg_fat = 0
        avg_carbs = 0
        avg_fiber = 0
        avg_sugar = 0
        avg_protein = 0

    # -------------------------
    # FOOD LIBRARY SEARCH
    # -------------------------

    search = request.args.get("search", "")

    if search:

        cursor.execute("""
            SELECT
                id,
                name,
                calories,
                fat,
                carbs,
                fiber,
                sugar,
                protein
            FROM foods
            WHERE name LIKE ?
            ORDER BY name
        """,
        (f"%{search}%",))

    else:

        cursor.execute("""
            SELECT
                id,
                name,
                calories,
                fat,
                carbs,
                fiber,
                sugar,
                protein
            FROM foods
            ORDER BY name
        """)

    foods = cursor.fetchall()

    conn.close()

    return render_template(
        "home.html",


        foods=foods,
        search=search,
        today_foods=today_foods,

        total_calories=total_calories,
        total_fat=total_fat,
        total_carbs=total_carbs,
        total_fiber=total_fiber,
        total_sugar=total_sugar,
        total_protein=total_protein,
        day_locked=day_locked,

        remaining_calories=remaining_calories,
        remaining_fat=remaining_fat,
        remaining_carbs=remaining_carbs,
        remaining_fiber=remaining_fiber,
        remaining_sugar=remaining_sugar,
        remaining_protein=remaining_protein,

        calorie_goal=CALORIE_GOAL,
        protein_goal=PROTEIN_GOAL,
        carb_goal=CARB_GOAL,
        fat_goal=FAT_GOAL,
        fiber_goal=FIBER_GOAL,
        sugar_goal=SUGAR_GOAL,

        avg_calories=avg_calories,
        avg_fat=avg_fat,
        avg_carbs=avg_carbs,
        avg_fiber=avg_fiber,
        avg_sugar=avg_sugar,
        avg_protein=avg_protein,
        days_logged=days_logged,
        selected_month=selected_month,
        
        selected_date=current_date,
        previous_date=previous_date,
        next_date=next_date
    )
    
@app.route("/rename_food/<int:food_id>", methods=["POST"])
def rename_food(food_id):

    new_name = request.form["name"]

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE foods
        SET name = ?
        WHERE id = ?
    """, (new_name, food_id))

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/lock-day", methods=["POST"])
def lock_day():

    log_date = request.form["log_date"]

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO locked_days (log_date)
        VALUES (?)
    """, (log_date,))

    conn.commit()
    conn.close()

    return redirect(f"/?date={log_date}")

@app.route("/unlock-day", methods=["POST"])
def unlock_day():

    log_date = request.form["log_date"]

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM locked_days
        WHERE log_date = ?
    """, (log_date,))

    conn.commit()
    conn.close()

    return redirect(f"/?date={log_date}")


@app.route("/settings", methods=["GET", "POST"])
def settings():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if request.method == "POST":

        cursor.execute("""
            INSERT OR REPLACE INTO goals
            (
                id,
                calories_goal,
                protein_goal,
                carbs_goal,
                fat_goal,
                fiber_goal,
                sugar_goal
            )

            VALUES
            (1,?,?,?,?,?,?)
        """,
        (
            request.form["calories"],
            request.form["protein"],
            request.form["carbs"],
            request.form["fat"],
            request.form["fiber"],
            request.form["sugar"]
        ))

        conn.commit()

        conn.close()

        return redirect("/")

    cursor.execute("""
        SELECT
            calories_goal,
            protein_goal,
            carbs_goal,
            fat_goal,
            fiber_goal,
            sugar_goal
        FROM goals
        WHERE id = 1
    """)

    goals = cursor.fetchone()

    conn.close()

    return render_template(
        "settings.html",
        goals=goals
    )


@app.route("/add-food", methods=["POST"])
def add_food():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO foods
        (
            name,
            calories,
            protein,
            carbs,
            fat,
            fiber,
            sugar
        )

        VALUES
        (?,?,?,?,?,?,?)
    """,
    (
        request.form["name"],
        request.form["calories"],
        request.form["protein"],
        request.form["carbs"],
        request.form["fat"],
        request.form["fiber"],
        request.form["sugar"]
    ))

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/delete-food/<int:food_id>")
def delete_food(food_id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM foods WHERE id=?",
        (food_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/delete-log/<int:log_id>")
def delete_log(log_id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM daily_log WHERE id=?",
        (log_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")



@app.route("/move-food-up/<int:log_id>")
def move_food_up(log_id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT log_date, order_position
        FROM daily_log
        WHERE id = ?
    """, (log_id,))

    current = cursor.fetchone()

    if current:

        log_date = current[0]
        position = current[1]

        cursor.execute("""
            SELECT id, order_position
            FROM daily_log
            WHERE log_date = ?
            AND order_position < ?
            ORDER BY order_position DESC
            LIMIT 1
        """, (log_date, position))

        other = cursor.fetchone()

        if other:

            cursor.execute("""
                UPDATE daily_log
                SET order_position = ?
                WHERE id = ?
            """, (other[1], log_id))

            cursor.execute("""
                UPDATE daily_log
                SET order_position = ?
                WHERE id = ?
            """, (position, other[0]))

            conn.commit()

    conn.close()

    return redirect(f"/?date={log_date}")


@app.route("/move-food-down/<int:log_id>")
def move_food_down(log_id):

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT log_date, order_position
        FROM daily_log
        WHERE id = ?
    """, (log_id,))

    current = cursor.fetchone()

    if current:

        log_date = current[0]
        position = current[1]

        cursor.execute("""
            SELECT id, order_position
            FROM daily_log
            WHERE log_date = ?
            AND order_position > ?
            ORDER BY order_position ASC
            LIMIT 1
        """, (log_date, position))

        other = cursor.fetchone()

        if other:

            cursor.execute("""
                UPDATE daily_log
                SET order_position = ?
                WHERE id = ?
            """, (other[1], log_id))

            cursor.execute("""
                UPDATE daily_log
                SET order_position = ?
                WHERE id = ?
            """, (position, other[0]))

            conn.commit()

    conn.close()

    return redirect(f"/?date={log_date}")


if __name__ == "__main__":
    app.run(debug=True)
