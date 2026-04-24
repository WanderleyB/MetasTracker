from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from . import database as db
from .models import Goal, Unit

flask_app = Flask(
    __name__,
    template_folder=str(Path(__file__).parent / "templates"),
    static_folder=str(Path(__file__).parent / "static"),
)


@flask_app.before_request
def ensure_db() -> None:
    db.init_db()


@flask_app.route("/")
def index():
    return render_template("index.html")


@flask_app.route("/api/goals")
def list_goals_route():
    year = request.args.get("year", date.today().year, type=int)
    month = request.args.get("month", date.today().month, type=int)
    goals = db.list_goals(year=year, month=month)
    progresses = [db.get_goal_progress(g) for g in goals]

    result = []
    for prog in progresses:
        g = prog.goal
        checkins = {c.date.isoformat(): c.done for c in prog.check_ins}
        result.append({
            "id": g.id,
            "name": g.name,
            "description": g.description,
            "target_label": g.target_label,
            "frequency": g.frequency.value,
            "year": g.year,
            "month": g.month,
            "completed_days": prog.completed_days,
            "total_days": prog.total_days,
            "completion_rate": round(prog.completion_rate, 1),
            "streak": prog.streak,
            "check_ins": checkins,
        })
    return jsonify(result)


@flask_app.route("/api/goals", methods=["POST"])
def create_goal_route():
    data = request.json
    goal = Goal(
        name=data["name"],
        description=data.get("description", ""),
        target_value=float(data["target_value"]),
        unit=Unit(data["unit"]),
        year=int(data["year"]),
        month=int(data["month"]),
    )
    created = db.create_goal(goal)
    return jsonify({"id": created.id, "name": created.name}), 201


@flask_app.route("/api/goals/<int:goal_id>", methods=["DELETE"])
def delete_goal_route(goal_id: int):
    db.delete_goal(goal_id)
    return jsonify({"ok": True})


@flask_app.route("/api/checkin", methods=["POST"])
def toggle_checkin_route():
    data = request.json
    target_date = date.fromisoformat(data["date"])
    _, done = db.toggle_checkin(int(data["goal_id"]), target_date)
    return jsonify({"done": done, "date": data["date"]})
