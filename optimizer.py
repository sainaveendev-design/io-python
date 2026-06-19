# optimizer.py

from models import Employee, Task
from cognitive_load_engine import calculate_cli
from ml_model import predict_overload


# -----------------------------------------------
# Skill Compatibility — RELAXED
# -----------------------------------------------

def is_skill_compatible(overloaded_emp: Employee, candidate_emp: Employee) -> bool:
    role1 = overloaded_emp.role.strip().lower()
    role2 = candidate_emp.role.strip().lower()
    if role1 == role2:
        return True
    if role1 in role2 or role2 in role1:
        return True
    return False


# -----------------------------------------------
# Score Candidate (lower = better)
# -----------------------------------------------

def score_candidate(emp: Employee, tasks: list) -> float:
    cli_data           = calculate_cli(emp, tasks)
    load_penalty       = cli_data["cognitive_load"]
    capability_reward  = (10 - emp.capability_score) * 2    # lower score = worse candidate
    performance_reward = (10 - emp.performance_rating) * 2  # lower rating = worse candidate
    delay_penalty      = emp.delay_history_score * 1.5

    # FIX: subtract capability/performance rewards instead of adding them
    # High capability & performance should REDUCE the score (lower = better candidate)

    return round(load_penalty - capability_reward - performance_reward + delay_penalty, 2)


# -----------------------------------------------
# ✅ NEW: Get ALL Candidates Ranked by Load
# Returns full ranked list for manager to choose from
# -----------------------------------------------

def get_ranked_candidates(overloaded_emp_id: int, db) -> dict:

    # Get overloaded employee
    overloaded_emp = db.query(Employee).filter(
        Employee.id == overloaded_emp_id
    ).first()

    if not overloaded_emp:
        return {"error": "Employee not found"}

    # Get their active tasks
    overloaded_tasks = db.query(Task).filter(
        Task.assigned_to == overloaded_emp_id,
        Task.status      == "active"
    ).all()

    # CLI + ML for overloaded employee
    cli_data  = calculate_cli(overloaded_emp, overloaded_tasks)
    ml_result = predict_overload(
        cognitive_load      = cli_data["cognitive_load"],
        capability_score    = overloaded_emp.capability_score,
        performance_rating  = overloaded_emp.performance_rating,
        delay_history_score = overloaded_emp.delay_history_score,
        active_task_count   = cli_data["active_tasks"],
        average_complexity  = cli_data["average_complexity"],
        emergency_tasks     = cli_data["emergency_tasks"]
    )

    # Get all other employees
    all_employees = db.query(Employee).filter(
        Employee.id != overloaded_emp_id
    ).all()

    candidates = []

    for emp in all_employees:
        candidate_tasks = db.query(Task).filter(
            Task.assigned_to == emp.id,
            Task.status      == "active"
        ).all()

        candidate_cli = calculate_cli(emp, candidate_tasks)
        candidate_ml  = predict_overload(
            cognitive_load      = candidate_cli["cognitive_load"],
            capability_score    = emp.capability_score,
            performance_rating  = emp.performance_rating,
            delay_history_score = emp.delay_history_score,
            active_task_count   = candidate_cli["active_tasks"],
            average_complexity  = candidate_cli["average_complexity"],
            emergency_tasks     = candidate_cli["emergency_tasks"]
        )

        score        = score_candidate(emp, candidate_tasks)
        skill_match  = is_skill_compatible(overloaded_emp, emp)

        candidates.append({
            "id"               : emp.id,
            "name"             : emp.name,
            "role"             : emp.role,
            "cognitive_load"   : candidate_cli["cognitive_load"],
            "status"           : candidate_cli["status"],
            "active_tasks"     : candidate_cli["active_tasks"],
            "average_complexity": candidate_cli["average_complexity"],
            "ml_prediction"    : candidate_ml["prediction"],
            "risk_level"       : candidate_ml["risk_level"],
            "capability_score" : emp.capability_score,
            "performance_rating": emp.performance_rating,
            "delay_history_score": emp.delay_history_score,
            "score"            : score,
            "skill_compatible" : skill_match,
        })

    # Sort by score — lowest is best
    candidates.sort(key=lambda x: x["score"])

    return {
        "overloaded_employee": {
            "id"            : overloaded_emp.id,
            "name"          : overloaded_emp.name,
            "role"          : overloaded_emp.role,
            "cognitive_load": cli_data["cognitive_load"],
            "status"        : cli_data["status"],
            "active_tasks"  : cli_data["active_tasks"],
            "ml_prediction" : ml_result["prediction"],
            "risk_level"    : ml_result["risk_level"],
        },
        "tasks": [
            {
                "id"           : t.id,
                "title"        : t.title,
                "complexity"   : t.complexity,
                "emergency_flag": t.emergency_flag,
                "deadline"     : str(t.deadline) if t.deadline else None,
            }
            for t in overloaded_tasks
        ],
        "candidates": candidates,
    }


# -----------------------------------------------
# Original Smart Reassign (AI auto-pick) — unchanged
# -----------------------------------------------

def find_best_candidate(overloaded_emp_id: int, db) -> dict:

    overloaded_emp = db.query(Employee).filter(
        Employee.id == overloaded_emp_id
    ).first()

    if not overloaded_emp:
        return {"error": "Employee not found"}

    overloaded_tasks = db.query(Task).filter(
        Task.assigned_to == overloaded_emp_id,
        Task.status      == "active"
    ).all()

    cli_data  = calculate_cli(overloaded_emp, overloaded_tasks)
    ml_result = predict_overload(
        cognitive_load      = cli_data["cognitive_load"],
        capability_score    = overloaded_emp.capability_score,
        performance_rating  = overloaded_emp.performance_rating,
        delay_history_score = overloaded_emp.delay_history_score,
        active_task_count   = cli_data["active_tasks"],
        average_complexity  = cli_data["average_complexity"],
        emergency_tasks     = cli_data["emergency_tasks"]
    )

    if ml_result["risk_level"] < 1:
        return {
            "message"       : "Employee is not overloaded. No reassignment needed ✅",
            "employee_id"   : overloaded_emp_id,
            "cognitive_load": cli_data["cognitive_load"],
            "status"        : cli_data["status"]
        }

    all_employees  = db.query(Employee).filter(Employee.id != overloaded_emp_id).all()
    compatible_pool = []
    fallback_pool   = []

    for emp in all_employees:
        candidate_tasks = db.query(Task).filter(
            Task.assigned_to == emp.id,
            Task.status      == "active"
        ).all()

        candidate_cli = calculate_cli(emp, candidate_tasks)
        if candidate_cli["cognitive_load"] >= 90:
            continue

        candidate_ml   = predict_overload(
            cognitive_load      = candidate_cli["cognitive_load"],
            capability_score    = emp.capability_score,
            performance_rating  = emp.performance_rating,
            delay_history_score = emp.delay_history_score,
            active_task_count   = candidate_cli["active_tasks"],
            average_complexity  = candidate_cli["average_complexity"],
            emergency_tasks     = candidate_cli["emergency_tasks"]
        )
        candidate_score = score_candidate(emp, candidate_tasks)

        entry = {"emp": emp, "cli": candidate_cli, "ml": candidate_ml, "score": candidate_score}

        if is_skill_compatible(overloaded_emp, emp):
            compatible_pool.append(entry)
        else:
            fallback_pool.append(entry)

    chosen_pool = compatible_pool if compatible_pool else fallback_pool

    if not chosen_pool:
        return {
            "message"            : "No suitable candidate found ⚠ — All employees are overloaded",
            "overloaded_employee": overloaded_emp.name,
            "cognitive_load"     : cli_data["cognitive_load"],
            "suggestion"         : "Consider reducing tasks manually or hiring more staff"
        }

    chosen_pool.sort(key=lambda x: x["score"])
    best = chosen_pool[0]

    low_priority_task = min(overloaded_tasks, key=lambda t: t.complexity) if overloaded_tasks else None
    match_type        = "Skill Compatible ✅" if compatible_pool else "Fallback Match ⚠ (Different Role)"

    return {
        "overloaded_employee": {
            "id"            : overloaded_emp.id,
            "name"          : overloaded_emp.name,
            "role"          : overloaded_emp.role,
            "cognitive_load": cli_data["cognitive_load"],
            "status"        : cli_data["status"],
            "ml_prediction" : ml_result["prediction"]
        },
        "best_candidate": {
            "id"              : best["emp"].id,
            "name"            : best["emp"].name,
            "role"            : best["emp"].role,
            "cognitive_load"  : best["cli"]["cognitive_load"],
            "status"          : best["cli"]["status"],
            "ml_prediction"   : best["ml"]["prediction"],
            "capability_score": best["emp"].capability_score,
            "match_type"      : match_type
        },
        "task_to_reassign": {
            "id"        : low_priority_task.id if low_priority_task else None,
            "title"     : low_priority_task.title if low_priority_task else None,
            "complexity": low_priority_task.complexity if low_priority_task else None
        },
        "message": "Smart reassignment suggestion ready ✅"
    }