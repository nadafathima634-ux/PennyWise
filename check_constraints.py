
from database import get_db_connection

connection = get_db_connection()

tables = [
    "users",
    "accounts",
    "categories",
    "transactions",
    "budgets",
    "savings_goals"
]

for table in tables:
    print(f"\n--- {table.upper()} ---")

    columns = connection.execute(
        f"PRAGMA table_info({table})"
    ).fetchall()

    for column in columns:
        print(
            column["name"],
            "| Type:", column["type"],
            "| Primary Key:", column["pk"]
        )

    foreign_keys = connection.execute(
        f"PRAGMA foreign_key_list({table})"
    ).fetchall()

    for fk in foreign_keys:
        print(
            "Foreign key:",
            fk["from"],
            "->",
            fk["table"],
            fk["to"]
        )

connection.close()
