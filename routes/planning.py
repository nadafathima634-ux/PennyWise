import math
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import date
from routes.auth import login_required
from database import get_db_connection

planning_bp = Blueprint("planning", __name__)


# =========================
# BUDGETS
# =========================

@planning_bp.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    user_id = session["user_id"]
    connection = get_db_connection()

    today = date.today()
    month = request.args.get("month", today.month, type=int)
    year = request.args.get("year", today.year, type=int)

    if request.method == "POST":
        category_id = request.form.get("category_id", type=int)
        limit_amount = request.form.get("limit_amount", type=float)
        selected_month = request.form.get("month", type=int)
        selected_year = request.form.get("year", type=int)
        budget_id = request.form.get("budget_id", type=int)

        if (
            not category_id or not limit_amount or limit_amount <= 0
            or not selected_month or not 1 <= selected_month <= 12
            or not selected_year or not 2000 <= selected_year <= 2100
        ):
            flash("Please enter valid budget details.", "error")
            connection.close()
            return redirect(url_for("planning.budgets"))

        category = connection.execute(
            """
            SELECT category_id FROM categories
            WHERE category_id = ? AND user_id = ? AND type = 'expense'
            """,
            (category_id, user_id)
        ).fetchone()

        if not category:
            flash("Invalid expense category.", "error")
            connection.close()
            return redirect(url_for("planning.budgets"))

        duplicate = connection.execute(
            """
            SELECT budget_id FROM budgets
            WHERE user_id = ? AND category_id = ?
            AND month = ? AND year = ?
            AND budget_id != COALESCE(?, -1)
            """,
            (user_id, category_id, selected_month, selected_year, budget_id)
        ).fetchone()

        if duplicate:
            flash("A budget already exists for this category and month.", "error")

        elif budget_id:
            connection.execute(
                """
                UPDATE budgets
                SET category_id = ?, month = ?, year = ?, limit_amount = ?
                WHERE budget_id = ? AND user_id = ?
                """,
                (category_id, selected_month, selected_year,
                 limit_amount, budget_id, user_id)
            )
            flash("Budget updated.", "success")

        else:
            connection.execute(
                """
                INSERT INTO budgets
                (user_id, category_id, month, year, limit_amount)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, category_id, selected_month,
                 selected_year, limit_amount)
            )
            flash("Budget created.", "success")

        connection.commit()
        connection.close()

        return redirect(url_for(
            "planning.budgets",
            month=selected_month,
            year=selected_year
        ))

    categories = connection.execute(
        """
        SELECT category_id, name FROM categories
        WHERE user_id = ? AND type = 'expense'
        ORDER BY name
        """,
        (user_id,)
    ).fetchall()

    rows = connection.execute(
        """
        SELECT b.*, c.name AS category_name,
        COALESCE(SUM(t.amount), 0) AS spent
        FROM budgets b
        JOIN categories c ON c.category_id = b.category_id
        LEFT JOIN transactions t
          ON t.category_id = b.category_id
          AND t.user_id = b.user_id
          AND substr(t.txn_date, 1, 7) =
              printf('%04d-%02d', b.year, b.month)
        WHERE b.user_id = ? AND b.month = ? AND b.year = ?
        GROUP BY b.budget_id
        ORDER BY c.name
        """,
        (user_id, month, year)
    ).fetchall()

    budget_list = []

    for row in rows:
        limit = float(row["limit_amount"])
        spent = float(row["spent"])
        percentage = spent / limit * 100 if limit else 0

        budget_list.append({
            "budget_id": row["budget_id"],
            "category_id": row["category_id"],
            "category_name": row["category_name"],
            "month": row["month"],
            "year": row["year"],
            "limit_amount": limit,
            "spent": spent,
            "remaining": limit - spent,
            "percentage": percentage,
            "status": (
                "over" if percentage > 100
                else "warning" if percentage >= 80
                else "good"
            )
        })

    edit_id = request.args.get("edit", type=int)
    edit_budget = None

    if edit_id:
        edit_budget = connection.execute(
            """
            SELECT * FROM budgets
            WHERE budget_id = ? AND user_id = ?
            """,
            (edit_id, user_id)
        ).fetchone()

    total_limit = sum(b["limit_amount"] for b in budget_list)
    total_spent = sum(b["spent"] for b in budget_list)

    connection.close()

    return render_template(
        "budgets.html",
        categories=categories,
        budgets=budget_list,
        edit_budget=edit_budget,
        selected_month=month,
        selected_year=year,
        total_limit=total_limit,
        total_spent=total_spent
    )


@planning_bp.route("/budgets/delete/<int:budget_id>", methods=["POST"])
@login_required
def delete_budget(budget_id):
    connection = get_db_connection()
    connection.execute(
        "DELETE FROM budgets WHERE budget_id = ? AND user_id = ?",
        (budget_id, session["user_id"])
    )
    connection.commit()
    connection.close()

    flash("Budget deleted.", "success")
    return redirect(url_for("planning.budgets"))


# =========================
# SAVINGS GOALS
# =========================

@planning_bp.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    user_id = session["user_id"]
    connection = get_db_connection()

    if request.method == "POST":
        name = request.form.get("goal_name", "").strip()
        target = request.form.get("target_amount", type=float)
        saved = request.form.get("saved_amount", type=float)
        target_date = request.form.get("target_date") or None
        goal_id = request.form.get("goal_id", type=int)

        if (
            not name or not target or target <= 0
            or saved is None or saved < 0 or saved > target
        ):
            flash("Please enter valid goal details.", "error")
            connection.close()
            return redirect(url_for("planning.goals"))

        if goal_id:
            connection.execute(
                """
                UPDATE savings_goals
                SET goal_name = ?, target_amount = ?,
                    saved_amount = ?, target_date = ?
                WHERE goal_id = ? AND user_id = ?
                """,
                (name, target, saved, target_date, goal_id, user_id)
            )
            flash("Savings goal updated.", "success")
        else:
            connection.execute(
                """
                INSERT INTO savings_goals
                (user_id, goal_name, target_amount, saved_amount, target_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, name, target, saved, target_date)
            )
            flash("Savings goal created.", "success")

        connection.commit()
        connection.close()
        return redirect(url_for("planning.goals"))

    rows = connection.execute(
        """
        SELECT * FROM savings_goals
        WHERE user_id = ?
        ORDER BY created_at DESC, goal_id DESC
        """,
        (user_id,)
    ).fetchall()

    goal_list = []

    for row in rows:
        target = float(row["target_amount"])
        saved = float(row["saved_amount"])
        percentage = saved / target * 100 if target else 0

        goal_list.append({
            "goal_id": row["goal_id"],
            "goal_name": row["goal_name"],
            "target_amount": target,
            "saved_amount": saved,
            "remaining": max(target - saved, 0),
            "percentage": percentage,
            "target_date": row["target_date"],
            "completed": saved >= target
        })

    edit_id = request.args.get("edit", type=int)
    edit_goal = None

    if edit_id:
        edit_goal = connection.execute(
            """
            SELECT * FROM savings_goals
            WHERE goal_id = ? AND user_id = ?
            """,
            (edit_id, user_id)
        ).fetchone()

    connection.close()

    return render_template(
        "goals.html",
        goals=goal_list,
        edit_goal=edit_goal
    )


@planning_bp.route("/goals/delete/<int:goal_id>", methods=["POST"])
@login_required
def delete_goal(goal_id):
    connection = get_db_connection()
    connection.execute(
        "DELETE FROM savings_goals WHERE goal_id = ? AND user_id = ?",
        (goal_id, session["user_id"])
    )
    connection.commit()
    connection.close()

    flash("Savings goal deleted.", "success")
    return redirect(url_for("planning.goals"))
