from database import get_db_connection
connection = get_db_connection()
columns = connection.execute(
    "PRAGMA table_info(transactions)"
).fetchall()

column_names = [column["name"] for column in columns]

if "payment_method" not in column_names:
    connection.execute("""
        ALTER TABLE transactions
        ADD COLUMN payment_method TEXT NOT NULL DEFAULT 'Other'
    """)
    print("Payment method column added successfully!")
else:
    print("Payment method column already exists.")

connection.commit()
connection.close()
print("Database migration completed.")