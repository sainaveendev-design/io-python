# smart_analysis.py
# Smart Employee Analysis Engine
# Identifies who works efficiently with low load but high output

from models import Employee, Task, PerformanceHistory
from cognitive_load_engine import calculate_cli
from ml_model import predict_overload
from datetime import date


# -----------------------------------------------
# Smart Score Formula
# Higher = Smarter Worker
# -----------------------------------------------

def calculate_smart_score(
    performance_rating: float,
    capability_score: float,
    cognitive_load: float,
    completed_tasks: int,
    avg_complexity: float,
    delay_history_score: float,
    emergency_handled: int
) -> float:
    """
    Smart Score = how much output with how little load.

    Formula:
    - High performance + high capability = good
    - Low cognitive load = efficient (not just busy)
    - More completed tasks = productive
    - High complexity tasks handled = skilled
    - Low delay history = reliable
    - Emergency tasks handled = dependable
    """

    # Output score — reward performance and capability
    output_score = (performance_rating * 5) + (capability_score * 4)

    # Productivity score — reward completed tasks and complexity
    productivity_score = (completed_tasks * 3) + (avg_complexity * 2)

    # Efficiency bonus — lower load with more output = smarter
    # If load is low but output is high, that's smart work
    if cognitive_load > 0:
        efficiency_ratio = (productivity_score / cognitive_load) * 10
    else:
        efficiency_ratio = productivity_score * 1.5

    # Reliability score — low delay, handles emergencies
    reliability_score = ((10 - delay_history_score) * 3) + (emergency_handled * 2)

    # Final smart score
    smart_score = round(
        output_score + efficiency_ratio + reliability_score, 2
    )

    return min(smart_score, 100)


# -----------------------------------------------
# Get Smart Worker Badge
# -----------------------------------------------

def get_smart_badge(smart_score: float, rank: int) -> str:
    if rank == 1:
        return "🏆 Top Smart Worker"
    elif rank == 2:
        return "🥈 Smart Performer"
    elif rank == 3:
        return "🥉 Efficient Worker"
    elif smart_score >= 70:
        return "⚡ High Efficiency"
    elif smart_score >= 50:
        return "✅ Steady Performer"
    else:
        return "📋 Regular Worker"


# -----------------------------------------------
# Get Smart Worker Insight
# -----------------------------------------------

def get_insight(emp_data: dict) -> str:
    insights = []

    if emp_data["cognitive_load"] < 40 and emp_data["completed_tasks"] >= 3:
        insights.append("Handles tasks efficiently with low cognitive pressure")

    if emp_data["capability_score"] >= 8:
        insights.append("High capability — suitable for complex assignments")

    if emp_data["performance_rating"] >= 8:
        insights.append("Consistently high performer")

    if emp_data["delay_history_score"] <= 2:
        insights.append("Very reliable — rarely delays tasks")

    if emp_data["emergency_tasks_handled"] >= 2:
        insights.append("Dependable in emergency situations")

    if emp_data["avg_complexity"] >= 7:
        insights.append("Handles high complexity tasks well")

    if not insights:
        insights.append("Consistent contributor to the team")

    return " | ".join(insights)


# -----------------------------------------------
# Main Smart Analysis Function
# -----------------------------------------------

def analyse_smart_workers(db) -> dict:
    """
    Analyses all employees and ranks them by smart work score.
    Returns leaderboard, top performer, team insights.
    """

    employees = db.query(Employee).all()

    if not employees:
        return {"message": "No employees found", "leaderboard": []}

    results = []

    for emp in employees:

        # Active tasks
        active_tasks = db.query(Task).filter(
            Task.assigned_to == emp.id,
            Task.status == "active"
        ).all()

        # Completed tasks
        completed_tasks = db.query(Task).filter(
            Task.assigned_to == emp.id,
            Task.status == "completed"
        ).all()

        # CLI calculation
        cli_data = calculate_cli(emp, active_tasks)

        # ML prediction
        ml_result = predict_overload(
            cognitive_load      = cli_data["cognitive_load"],
            capability_score    = emp.capability_score,
            performance_rating  = emp.performance_rating,
            delay_history_score = emp.delay_history_score,
            active_task_count   = cli_data["active_tasks"],
            average_complexity  = cli_data["average_complexity"],
            emergency_tasks     = cli_data["emergency_tasks"]
        )

        # Completed task stats
        completed_count  = len(completed_tasks)
        avg_complexity   = (
            round(sum(t.complexity for t in completed_tasks) / completed_count, 2)
            if completed_count > 0 else 0
        )
        emergency_handled = sum(1 for t in completed_tasks if t.emergency_flag)

        # Smart Score
        smart_score = calculate_smart_score(
            performance_rating  = emp.performance_rating,
            capability_score    = emp.capability_score,
            cognitive_load      = cli_data["cognitive_load"],
            completed_tasks     = completed_count,
            avg_complexity      = avg_complexity,
            delay_history_score = emp.delay_history_score,
            emergency_handled   = emergency_handled
        )

        results.append({
            "employee_id"           : emp.id,
            "name"                  : emp.name,
            "role"                  : emp.role,
            "smart_score"           : smart_score,
            "cognitive_load"        : cli_data["cognitive_load"],
            "load_status"           : cli_data["status"],
            "active_tasks"          : cli_data["active_tasks"],
            "completed_tasks"       : completed_count,
            "avg_complexity"        : avg_complexity,
            "emergency_tasks_handled": emergency_handled,
            "capability_score"      : emp.capability_score,
            "performance_rating"    : emp.performance_rating,
            "delay_history_score"   : emp.delay_history_score,
            "ml_prediction"         : ml_result["prediction"],
            "risk_level"            : ml_result["risk_level"],
        })

    # Sort by smart score descending
    results.sort(key=lambda x: x["smart_score"], reverse=True)

    # Add rank and badge and insight
    leaderboard = []
    for rank, emp_data in enumerate(results, start=1):
        emp_data["rank"]    = rank
        emp_data["badge"]   = get_smart_badge(emp_data["smart_score"], rank)
        emp_data["insight"] = get_insight(emp_data)
        leaderboard.append(emp_data)

    # Team summary
    total_employees    = len(leaderboard)
    avg_smart_score    = round(sum(e["smart_score"] for e in leaderboard) / total_employees, 2)
    avg_load           = round(sum(e["cognitive_load"] for e in leaderboard) / total_employees, 2)
    total_completed    = sum(e["completed_tasks"] for e in leaderboard)
    underutilized      = [e for e in leaderboard if e["cognitive_load"] < 30 and e["active_tasks"] < 2]
    overloaded         = [e for e in leaderboard if e["risk_level"] >= 2]

    return {
        "leaderboard"     : leaderboard,
        "top_smart_worker": leaderboard[0] if leaderboard else None,
        "team_summary": {
            "total_employees"       : total_employees,
            "avg_smart_score"       : avg_smart_score,
            "avg_cognitive_load"    : avg_load,
            "total_completed_tasks" : total_completed,
            "underutilized_count"   : len(underutilized),
            "overloaded_count"      : len(overloaded),
            "underutilized_employees": [
                {"id": e["employee_id"], "name": e["name"], "load": e["cognitive_load"]}
                for e in underutilized
            ],
        }
    }


# -----------------------------------------------
# Single Employee Smart Analysis
# -----------------------------------------------

def analyse_single_employee(emp_id: int, db) -> dict:
    """
    Detailed smart analysis for a single employee.
    """

    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        return {"error": "Employee not found"}

    active_tasks    = db.query(Task).filter(Task.assigned_to == emp_id, Task.status == "active").all()
    completed_tasks = db.query(Task).filter(Task.assigned_to == emp_id, Task.status == "completed").all()
    pending_tasks   = db.query(Task).filter(Task.assigned_to == emp_id, Task.status == "pending").all()

    cli_data  = calculate_cli(emp, active_tasks)
    ml_result = predict_overload(
        cognitive_load      = cli_data["cognitive_load"],
        capability_score    = emp.capability_score,
        performance_rating  = emp.performance_rating,
        delay_history_score = emp.delay_history_score,
        active_task_count   = cli_data["active_tasks"],
        average_complexity  = cli_data["average_complexity"],
        emergency_tasks     = cli_data["emergency_tasks"]
    )

    completed_count   = len(completed_tasks)
    avg_complexity    = (
        round(sum(t.complexity for t in completed_tasks) / completed_count, 2)
        if completed_count > 0 else 0
    )
    emergency_handled = sum(1 for t in completed_tasks if t.emergency_flag)

    smart_score = calculate_smart_score(
        performance_rating  = emp.performance_rating,
        capability_score    = emp.capability_score,
        cognitive_load      = cli_data["cognitive_load"],
        completed_tasks     = completed_count,
        avg_complexity      = avg_complexity,
        delay_history_score = emp.delay_history_score,
        emergency_handled   = emergency_handled
    )

    emp_data = {
        "employee_id"           : emp.id,
        "name"                  : emp.name,
        "role"                  : emp.role,
        "smart_score"           : smart_score,
        "cognitive_load"        : cli_data["cognitive_load"],
        "load_status"           : cli_data["status"],
        "active_tasks"          : cli_data["active_tasks"],
        "completed_tasks"       : completed_count,
        "pending_tasks"         : len(pending_tasks),
        "avg_complexity"        : avg_complexity,
        "emergency_tasks_handled": emergency_handled,
        "capability_score"      : emp.capability_score,
        "performance_rating"    : emp.performance_rating,
        "delay_history_score"   : emp.delay_history_score,
        "ml_prediction"         : ml_result["prediction"],
        "risk_level"            : ml_result["risk_level"],
    }

    emp_data["badge"]   = get_smart_badge(smart_score, rank=0)
    emp_data["insight"] = get_insight(emp_data)

    # Task breakdown
    emp_data["active_task_list"] = [
        {
            "id"            : t.id,
            "title"         : t.title,
            "complexity"    : t.complexity,
            "emergency_flag": t.emergency_flag,
            "deadline"      : str(t.deadline) if t.deadline else None,
        }
        for t in active_tasks
    ]

    emp_data["completed_task_list"] = [
        {
            "id"            : t.id,
            "title"         : t.title,
            "complexity"    : t.complexity,
            "emergency_flag": t.emergency_flag,
        }
        for t in completed_tasks
    ]

    return emp_data