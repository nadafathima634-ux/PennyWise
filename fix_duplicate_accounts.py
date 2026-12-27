
from database import get_db_connection

connection = get_db_connection()

try:
    connection.execute("BEGIN")

    users = connection.execute("""
        SELECT DISTINCT user_id FROM accounts
    """).fetchall()

    for user in users:
        user_id = user["user_id"]

        accounts = connection.execute("""
            SELECT account_id, name
            FROM accounts
            WHERE user_id = ?
            ORDER BY account_id
        """, (user_id,)).fetchall()

        keep_accounts = {}

        for account in accounts:
            name = account["name"].strip().lower()

            if name not in keep_accounts:
                keep_accounts[name] = account["account_id"]

            else:
                old_id = account["account_id"]
                keep_id = keep_accounts[name]

                # Move transactions to the original account
                connection.execute("""
                    UPDATE transactions
                    SET account_id = ?
                    WHERE account_id = ? AND user_id = ?
                """, (keep_id, old_id, user_id))

                # Delete duplicate account
                connection.execute("""
                    DELETE FROM accounts
                    WHERE account_id = ? AND user_id = ?
                """, (old_id, user_id))

    connection.commit()
    print("Duplicate accounts consolidated successfully!")

except Exception as error:
    connection.rollback()
    print("Error:", error)

finally:
    connection.close()
