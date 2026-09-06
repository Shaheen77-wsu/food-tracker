from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import date

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def home():

    selected_date = request.args.get(
        "date",
        date.today().isoformat()
    )

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()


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


        cursor.execute("""
            INSERT INTO daily_log
            (food_id, quantity, log_date)
            VALUES (?, ?, ?)
        """,
        (
            food_id,
            quantity,
            log_date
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



    remaining_calories = round(CALORIE_GOAL - total_calories,1)
    remaining_fat = round(FAT_GOAL - total_fat,1)
    remaining_carbs = round(CARB_GOAL - total_carbs,1)
    remaining_fiber = round(FIBER_GOAL - total_fiber,1)
    remaining_sugar = round(SUGAR_GOAL - total_sugar,1)
    remaining_protein = round(PROTEIN_GOAL - total_protein,1)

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

    selected_date=selected_date,

    foods=foods,
    search=search,
    today_foods=today_foods,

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
    selected_month=selected_month
)



@app.route("/settings", methods=["GET","POST"])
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



if __name__ == "__main__":
    app.run(debug=True)

