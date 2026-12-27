
from database import get_db_connection

connection = get_db_connection()

print("\nACCOUNT USAGE")
print("--------------------")

accounts = connection.execute("""
    SELECT
        a.account_id,
        a.name,
        COUNT(t.txn_id) AS transaction_count
    FROM accounts a
    LEFT JOIN transactions t
        ON a.account_id = t.account_id
       AND a.user_id = t.user_id
    WHERE a.user_id = 2
    GROUP BY a.account_id, a.name
    ORDER BY a.name, a.account_id
""").fetchall()

for account in accounts:
    print(dict(account))

print("\nCATEGORIES")
print("--------------------")

categories = connection.execute("""
    SELECT category_id, name, type, user_id
    FROM categories
    WHERE user_id = 2
    ORDER BY type, name
""").fetchall()

for category in categories:
    print(dict(category))

connection.close()