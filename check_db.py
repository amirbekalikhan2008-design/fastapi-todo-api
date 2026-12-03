import sqlite3
db = sqlite3.connect("todos.db")
tables = db.execute(
    "SELECT name FROM sqlite_master WHERE type = 'table'"
).fetchall()
print("Дерекқордағы кестелер:", tables)
db.close()