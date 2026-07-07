from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import date

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def home():

    CALORIE_GOAL = 2400
    FAT_GOAL = 75
    CARB_GOAL = 275
    FIBER_GOAL = 25
    SUGAR_GOAL = 60
    PROTEIN_GOAL = 130

    selected_date = request.args.get(
        "date",
        date.today().isoformat()
    )

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # -------------------------
    # ADD FOOD TO SELECTED DAY
    # -------------------------
    if request.method == "POST":

        food_id = request.form["food_id"]
        quantity = request.form["quantity"]
        log_date = request.form["log_date"]

        cursor.execute("""
            INSERT INTO daily_log
            (food_id, quantity, log_date)
            VALUES (?, ?, ?)
        """, (food_id, quantity, log_date))

        conn.commit()

        conn.close()

        return redirect(f"/?date={log_date}")

    # -------------------------
    # GET LOGS FOR SELECTED DAY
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
    """, (selected_date,))

    rows = cursor.fetchall()

    total_calories = 0
    total_fat = 0
    total_carbs = 0
    total_fiber = 0
    total_sugar = 0
    total_protein = 0

    for row in rows:

        total_calories += row[2] * row[8]
        total_fat += row[3] * row[8]
        total_carbs += row[4] * row[8]
        total_fiber += row[5] * row[8]
        total_sugar += row[6] * row[8]
        total_protein += row[7] * row[8]

    total_calories = round(total_calories, 1)
    total_fat = round(total_fat, 1)
    total_carbs = round(total_carbs, 1)
    total_fiber = round(total_fiber, 1)
    total_sugar = round(total_sugar, 1)
    total_protein = round(total_protein, 1)

    remaining_calories = round(CALORIE_GOAL - total_calories, 1)
    remaining_fat = round(FAT_GOAL - total_fat, 1)
    remaining_carbs = round(CARB_GOAL - total_carbs, 1)
    remaining_fiber = round(FIBER_GOAL - total_fiber, 1)
    remaining_sugar = round(SUGAR_GOAL - total_sugar, 1)
    remaining_protein = round(PROTEIN_GOAL - total_protein, 1)

    cursor.execute("""
        SELECT id, name
        FROM foods
        ORDER BY name
    """)

    foods = cursor.fetchall()

    conn.close()

    return render_template(
        "home.html",

        selected_date=selected_date,

        foods=foods,
        today_foods=rows,

        total_calories=total_calories,
        total_fat=total_fat,
        total_carbs=total_carbs,
        total_fiber=total_fiber,
        total_sugar=total_sugar,
        total_protein=total_protein,

        remaining_calories=remaining_calories,
        remaining_fat=remaining_fat,
        remaining_carbs=remaining_carbs,
        remaining_fiber=remaining_fiber,
        remaining_sugar=remaining_sugar,
        remaining_protein=remaining_protein
    )


@app.route("/add-food", methods=["POST"])
def add_food():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO foods
        (name, calories, protein, carbs, fat, fiber, sugar)
        VALUES (?, ?, ?, ?, ?, ?, ?)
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
        "DELETE FROM foods WHERE id = ?",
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
        "DELETE FROM daily_log WHERE id = ?",
        (log_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)