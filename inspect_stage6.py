
from database import get_db_connection

connection = get_db_connection()

tables = ["budgets", "savings_goals", "categories"]

for table in tables:
    print(f"\n{'=' * 40}")
    print(f"TABLE: {table}")
    print("=" * 40)

    columns = connection.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    for column in columns:
        print(dict(column))

connection.close()
