
from datetime import date

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, abort
)

from routes.auth import login_required
from routes.defaults import ensure_default_data
from database import get_db_connection


transactions_bp = Blueprint("transactions", __name__)


# Payment methods displayed in the templates
PAYMENT_METHODS = [
    "Cash",
    "UPI",
    "Credit Card",
    "Debit Card",
    "Bank Transfer",
    "Other"
]


# Payment methods allowed for each account
ACCOUNT_PAYMENT_METHODS = {
    "cash": ["Cash"],
    "bank": ["UPI", "Credit Card", "Debit Card", "Bank Transfer", "Other"]
}


def valid_transaction_data(connection, user_id, form):

    txn_type = form.get("type", "")
    account_id = form.get("account_id")
    category_id = form.get("category_id")
    payment_method = form.get("payment_method", "")
    txn_date = form.get("txn_date", "")
    note = form.get("note", "").strip()

    try:
        amount = float(form.get("amount", ""))
    except (ValueError, TypeError):
        return None, "Enter a valid amount."

    if amount <= 0:
        return None, "Amount must be greater than zero."

    if txn_type not in ("income", "expense"):
        return None, "Choose a valid transaction type."

    if not payment_method:
        return None, "Choose a valid payment method."

    # Check account and get its name
    account = connection.execute(
        """
        SELECT account_id, name
        FROM accounts
        WHERE account_id = ? AND user_id = ?
        """,
        (account_id, user_id)
    ).fetchone()

    if not account:
        return None, "Choose a valid account."

    # Check whether the payment method matches the account
    account_name = account["name"].strip().lower()

    allowed_methods = ACCOUNT_PAYMENT_METHODS.get(account_name, [])

    if payment_method not in allowed_methods:
        return None, "Choose a payment method matching your account."

    # Validate transaction date
    try:
        parsed_date = date.fromisoformat(txn_date)

        if parsed_date > date.today():
            return None, "Future transaction dates are not allowed."

    except (ValueError, TypeError):
        return None, "Enter a valid transaction date."

    # Check category
    category = connection.execute(
        """
        SELECT category_id
        FROM categories
        WHERE category_id = ?
        AND user_id = ?
        AND type = ?
        """,
        (category_id, user_id, txn_type)
    ).fetchone()

    if not category:
        return None, "Choose a category matching the transaction type."

    return {
        "account_id": account["account_id"],
        "category_id": category["category_id"],
        "payment_method": payment_method,
        "amount": amount,
        "txn_date": txn_date,
        "note": note
    }, None


# ----------------------------------
# ADD AND VIEW ALL TRANSACTIONS
# ----------------------------------

@transactions_bp.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():

    user_id = session["user_id"]
    connection = get_db_connection()

    ensure_default_data(connection, user_id)

    message = ""

    if request.method == "POST":

        data, error = valid_transaction_data(
            connection, user_id, request.form
        )

        if error:
            message = error

        else:
            connection.execute(
                """
                INSERT INTO transactions
                (
                    user_id, account_id, category_id,
                    amount, txn_date, note, payment_method
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    data["account_id"],
                    data["category_id"],
                    data["amount"],
                    data["txn_date"],
                    data["note"],
                    data["payment_method"]
                )
            )

            connection.commit()
            connection.close()

            return redirect(url_for("transactions.transactions"))

    search = request.args.get("search", "").strip()
    txn_type = request.args.get("type", "")

    query = """
        SELECT
            t.txn_id,
            t.amount,
            t.txn_date,
            t.note,
            t.payment_method,
            a.name AS account_name,
            c.name AS category_name,
            c.type AS category_type,
            strftime('%d/%m/%Y', t.txn_date) AS display_date

        FROM transactions t

        JOIN accounts a
            ON t.account_id = a.account_id

        JOIN categories c
            ON t.category_id = c.category_id

        WHERE t.user_id = ?
    """

    parameters = [user_id]

    if txn_type in ("income", "expense"):
        query += " AND c.type = ?"
        parameters.append(txn_type)

    if search:
        query += """
            AND (
                c.name LIKE ?
                OR a.name LIKE ?
                OR t.note LIKE ?
                OR t.payment_method LIKE ?
            )
        """

        search_value = f"%{search}%"
        parameters.extend([search_value] * 4)

    query += " ORDER BY t.txn_date DESC, t.txn_id DESC"

    records = connection.execute(query, parameters).fetchall()

    # Only Cash and Bank accounts are shown
    accounts = connection.execute(
        """
        SELECT *
        FROM accounts
        WHERE user_id = ?
        AND LOWER(name) != 'upi'
        ORDER BY name
        """,
        (user_id,)
    ).fetchall()

    categories = connection.execute(
        """
        SELECT *
        FROM categories
        WHERE user_id = ?
        ORDER BY type, name
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "transactions.html",
        records=records,
        accounts=accounts,
        categories=categories,
        payment_methods=PAYMENT_METHODS,
        message=message,
        search=search,
        selected_type=txn_type
    )


# ----------------------------------
# EDIT TRANSACTION
# ----------------------------------

@transactions_bp.route(
    "/transactions/edit/<int:txn_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_transaction(txn_id):

    user_id = session["user_id"]
    connection = get_db_connection()

    transaction = connection.execute(
        """
        SELECT t.*, c.type AS category_type
        FROM transactions t
        JOIN categories c
            ON t.category_id = c.category_id
        WHERE t.txn_id = ? AND t.user_id = ?
        """,
        (txn_id, user_id)
    ).fetchone()

    if not transaction:
        connection.close()
        abort(404)

    message = ""

    if request.method == "POST":

        data, error = valid_transaction_data(
            connection, user_id, request.form
        )

        if error:
            message = error

        else:
            connection.execute(
                """
                UPDATE transactions
                SET account_id = ?,
                    category_id = ?,
                    amount = ?,
                    txn_date = ?,
                    note = ?,
                    payment_method = ?
                WHERE txn_id = ? AND user_id = ?
                """,
                (
                    data["account_id"],
                    data["category_id"],
                    data["amount"],
                    data["txn_date"],
                    data["note"],
                    data["payment_method"],
                    txn_id,
                    user_id
                )
            )

            connection.commit()
            connection.close()

            return redirect(url_for("transactions.transactions"))

    accounts = connection.execute(
        """
        SELECT *
        FROM accounts
        WHERE user_id = ?
        AND LOWER(name) != 'upi'
        ORDER BY name
        """,
        (user_id,)
    ).fetchall()

    categories = connection.execute(
        """
        SELECT *
        FROM categories
        WHERE user_id = ?
        ORDER BY type, name
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "edit_transaction.html",
        transaction=transaction,
        accounts=accounts,
        categories=categories,
        payment_methods=PAYMENT_METHODS,
        message=message
    )


# ----------------------------------
# VIEW SINGLE TRANSACTION
# ----------------------------------

@transactions_bp.route("/transactions/view/<int:txn_id>")
@login_required
def view_transaction(txn_id):

    connection = get_db_connection()

    record = connection.execute(
        """
        SELECT
            t.*,
            a.name AS account_name,
            c.name AS category_name,
            c.type AS category_type,
            strftime('%d/%m/%Y', t.txn_date) AS display_date

        FROM transactions t

        JOIN accounts a
            ON t.account_id = a.account_id

        JOIN categories c
            ON t.category_id = c.category_id

        WHERE t.txn_id = ? AND t.user_id = ?
        """,
        (txn_id, session["user_id"])
    ).fetchone()

    connection.close()

    if not record:
        abort(404)

    return render_template(
        "transaction_detail.html",
        record=record
    )


# ----------------------------------
# DELETE TRANSACTION
# ----------------------------------

@transactions_bp.route(
    "/transactions/delete/<int:txn_id>",
    methods=["POST"]
)
@login_required
def delete_transaction(txn_id):

    connection = get_db_connection()

    connection.execute(
        """
        DELETE FROM transactions
        WHERE txn_id = ? AND user_id = ?
        """,
        (txn_id, session["user_id"])
    )

    connection.commit()
    connection.close()

    return redirect(url_for("transactions.transactions"))


# ----------------------------------
# CUSTOM CATEGORY MANAGEMENT
# ----------------------------------

@transactions_bp.route("/categories", methods=["GET", "POST"])
@login_required
def manage_categories():

    user_id = session["user_id"]
    connection = get_db_connection()
    message = ""

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        category_type = request.form.get("type", "")

        if not name or len(name) > 40:
            message = "Category name must contain 1 to 40 characters."

        elif category_type not in ("income", "expense"):
            message = "Choose a valid category type."

        else:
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

            if existing:
                message = "This category already exists."

            else:
                connection.execute(
                    """
                    INSERT INTO categories (user_id, name, type)
                    VALUES (?, ?, ?)
                    """,
                    (user_id, name, category_type)
                )

                connection.commit()

    categories = connection.execute(
        """
        SELECT *
        FROM categories
        WHERE user_id = ?
        ORDER BY type, name
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "categories.html",
        categories=categories,
        message=message
    )


# ----------------------------------
# RENAME CATEGORY
# ----------------------------------

@transactions_bp.route(
    "/categories/rename/<int:category_id>",
    methods=["POST"]
)
@login_required
def rename_category(category_id):

    user_id = session["user_id"]
    name = request.form.get("name", "").strip()

    if not name or len(name) > 40:
        return redirect(url_for("transactions.manage_categories"))

    connection = get_db_connection()

    connection.execute(
        """
        UPDATE categories
        SET name = ?
        WHERE category_id = ? AND user_id = ?
        """,
        (name, category_id, user_id)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("transactions.manage_categories"))


# ----------------------------------
# DELETE CATEGORY
# ----------------------------------

@transactions_bp.route(
    "/categories/delete/<int:category_id>",
    methods=["POST"]
)
@login_required
def delete_category(category_id):

    user_id = session["user_id"]
    connection = get_db_connection()

    used = connection.execute(
        """
        SELECT txn_id
        FROM transactions
        WHERE category_id = ? AND user_id = ?
        LIMIT 1
        """,
        (category_id, user_id)
    ).fetchone()

    budget_used = connection.execute(
        """
        SELECT budget_id
        FROM budgets
        WHERE category_id = ? AND user_id = ?
        LIMIT 1
        """,
        (category_id, user_id)
    ).fetchone()

    if not used and not budget_used:
        connection.execute(
            """
            DELETE FROM categories
            WHERE category_id = ? AND user_id = ?
            """,
            (category_id, user_id)
        )

        connection.commit()

    connection.close()

    return redirect(url_for("transactions.manage_categories"))
