
from flask import Blueprint, render_template, request, session
from datetime import date
from calendar import month_name

from routes.auth import login_required
from database import get_db_connection


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():

    user_id = session["user_id"]

    today = date.today()

    # Selected month and year
    try:
        selected_month = int(request.args.get("month", today.month))
        selected_year = int(request.args.get("year", today.year))

        if not 1 <= selected_month <= 12:
            raise ValueError

        if not 2000 <= selected_year <= 2100:
            raise ValueError

    except (ValueError, TypeError):
        selected_month = today.month
        selected_year = today.year

    month_start = (
        f"{selected_year}-{selected_month:02d}-01"
    )

    if selected_month == 12:
        next_month = f"{selected_year + 1}-01-01"
    else:
        next_month = (
            f"{selected_year}-{selected_month + 1:02d}-01"
        )

    selected_month_name = month_name[selected_month]

    connection = get_db_connection()

    # ------------------------------------------------
    # 1. MONTHLY INCOME AND EXPENSE SUMMARY
    # ------------------------------------------------

    summary = connection.execute(
        """
        SELECT
            COALESCE(SUM(
                CASE WHEN c.type = 'income'
                THEN t.amount ELSE 0 END
            ), 0) AS total_income,

            COALESCE(SUM(
                CASE WHEN c.type = 'expense'
                THEN t.amount ELSE 0 END
            ), 0) AS total_expenses

        FROM transactions t

        JOIN categories c
            ON t.category_id = c.category_id

        WHERE t.user_id = ?
          AND t.txn_date >= ?
          AND t.txn_date < ?
        """,
        (user_id, month_start, next_month)
    ).fetchone()

    total_income = float(summary["total_income"] or 0)
    total_expenses = float(summary["total_expenses"] or 0)

    net_balance = total_income - total_expenses

    # ------------------------------------------------
    # 2. EXPENSE CATEGORY BREAKDOWN
    # ------------------------------------------------

    expense_categories = connection.execute(
        """
        SELECT
            c.name,
            COALESCE(SUM(t.amount), 0) AS total

        FROM transactions t

        JOIN categories c
            ON t.category_id = c.category_id

        WHERE t.user_id = ?
          AND c.type = 'expense'
          AND t.txn_date >= ?
          AND t.txn_date < ?

        GROUP BY c.category_id, c.name

        ORDER BY total DESC
        """,
        (user_id, month_start, next_month)
    ).fetchall()

    expense_categories = [
        dict(row) for row in expense_categories
    ]

    expense_total = sum(
        float(item["total"]) for item in expense_categories
    )

    for item in expense_categories:
        item["percentage"] = (
            float(item["total"]) / expense_total * 100
            if expense_total > 0 else 0
        )

    # ------------------------------------------------
    # 3. INCOME CATEGORY BREAKDOWN
    # ------------------------------------------------

    income_categories = connection.execute(
        """
        SELECT
            c.name,
            COALESCE(SUM(t.amount), 0) AS total

        FROM transactions t

        JOIN categories c
            ON t.category_id = c.category_id

        WHERE t.user_id = ?
          AND c.type = 'income'
          AND t.txn_date >= ?
          AND t.txn_date < ?

        GROUP BY c.category_id, c.name

        ORDER BY total DESC
        """,
        (user_id, month_start, next_month)
    ).fetchall()

    income_categories = [
        dict(row) for row in income_categories
    ]

    income_total = sum(
        float(item["total"]) for item in income_categories
    )

    for item in income_categories:
        item["percentage"] = (
            float(item["total"]) / income_total * 100
            if income_total > 0 else 0
        )

    # ------------------------------------------------
    # 4. RECENT TRANSACTIONS
    # ------------------------------------------------

    recent_transactions = connection.execute(
        """
        SELECT
            t.txn_id,
            t.amount,
            t.txn_date,
            t.note,
            c.name AS category_name,
            c.type AS transaction_type

        FROM transactions t

        JOIN categories c
            ON t.category_id = c.category_id

        WHERE t.user_id = ?

        ORDER BY t.txn_date DESC, t.txn_id DESC

        LIMIT 6
        """,
        (user_id,)
    ).fetchall()

    # ------------------------------------------------
    # 5. BUDGET PROGRESS
    # ------------------------------------------------

    budgets = connection.execute(
        """
        SELECT
            b.budget_id,
            b.limit_amount,
            c.name AS category_name,

            COALESCE((
                SELECT SUM(t.amount)
                FROM transactions t
                WHERE t.user_id = b.user_id
                  AND t.category_id = b.category_id
                  AND t.txn_date >= ?
                  AND t.txn_date < ?
            ), 0) AS spent

        FROM budgets b

        JOIN categories c
            ON b.category_id = c.category_id

        WHERE b.user_id = ?
          AND b.month = ?
          AND b.year = ?

        ORDER BY c.name
        """,
        (
            month_start,
            next_month,
            user_id,
            selected_month,
            selected_year
        )
    ).fetchall()

    budget_list = []

    for budget in budgets:
        budget = dict(budget)

        limit_amount = float(budget["limit_amount"])
        spent = float(budget["spent"])

        budget["percentage"] = (
            spent / limit_amount * 100
            if limit_amount > 0 else 0
        )

        budget["remaining"] = limit_amount - spent

        budget_list.append(budget)

    # ------------------------------------------------
    # 6. SAVINGS GOALS
    # ------------------------------------------------

    goals = connection.execute(
        """
        SELECT
            goal_id,
            goal_name,
            target_amount,
            saved_amount,
            target_date

        FROM savings_goals

        WHERE user_id = ?

        ORDER BY goal_id DESC
        """,
        (user_id,)
    ).fetchall()

    goal_list = []

    for goal in goals:
        goal = dict(goal)

        target = float(goal["target_amount"])
        saved = float(goal["saved_amount"])

        goal["percentage"] = (
            saved / target * 100
            if target > 0 else 0
        )

        goal["remaining"] = max(target - saved, 0)

        goal_list.append(goal)

    connection.close()

    # ------------------------------------------------
    # 7. SEND DATA TO DASHBOARD TEMPLATE
    # ------------------------------------------------

    return render_template(
        "dashboard.html",

        total_income=total_income,
        total_expenses=total_expenses,
        net_balance=net_balance,

        expense_categories=expense_categories,
        income_categories=income_categories,

        recent_transactions=recent_transactions,

        budgets=budget_list,
        goals=goal_list,

        selected_month=selected_month,
        selected_year=selected_year,
        selected_month_name=selected_month_name
    )
