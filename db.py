import sqlite3

connection = sqlite3.connect("database.db")

with open("FoodTrack.sql") as f:
    connection.executescript(f.read())

connection.commit()
connection.close()

print("Database initialized successfully!")
