
def ensure_default_data(connection, user_id):

    # Default accounts: ONLY Cash and Bank
    accounts = ["Cash", "Bank"]

    for account in accounts:
        existing = connection.execute(
            """
            SELECT account_id
            FROM accounts
            WHERE user_id = ? AND name = ? COLLATE NOCASE
            """,
            (user_id, account)
        ).fetchone()

        if not existing:
            connection.execute(
                """
                INSERT INTO accounts
                (user_id, name, opening_balance)
                VALUES (?, ?, 0)
                """,
                (user_id, account)
            )

    # Default categories
    categories = [
        ("Salary", "income"),
        ("Freelance", "income"),
        ("Business", "income"),
        ("Scholarship", "income"),
        ("Interest", "income"),
        ("Gifts", "income"),
        ("Other Income", "income"),

        ("Food", "expense"),
        ("Transport", "expense"),
        ("Shopping", "expense"),
        ("Education", "expense"),
        ("Bills", "expense"),
        ("Healthcare", "expense"),
        ("Entertainment", "expense"),
        ("Travel", "expense"),
        ("Personal Care", "expense"),
        ("Rent", "expense"),
        ("Subscriptions", "expense"),
        ("Investments", "expense"),
        ("Other Expense", "expense")
    ]

    for name, category_type in categories:
        existing = connection.execute(
            """
            SELECT category_id
            FROM categories
            WHERE user_id = ?
            AND name = ? COLLATE NOCASE
            AND type = ?
            """,
            (user_id, name, category_type)
        ).fetchone()

        if not existing:
            connection.execute(
                """
                INSERT INTO categories
                (user_id, name, type)
                VALUES (?, ?, ?)
                """,
                (user_id, name, category_type)
            )

    connection.commit()
