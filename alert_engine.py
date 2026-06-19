# alert_engine.py

from models import Alert, Employee, Task
from cognitive_load_engine import calculate_cli
from ml_model import predict_overload


def get_suggestion(risk_level: int) -> str:
    if risk_level == 2:
        return "Immediate task reassignment recommended. Reduce active tasks."
    elif risk_level == 1:
        return "Monitor closely. Consider redistributing low priority tasks."
    else:
        return "Load is normal. No action needed."


def get_message(employee_name: str, status: str, cognitive_load: float) -> str:
    return (
        f"Employee {employee_name} has a cognitive load of "
        f"{cognitive_load}%. Current status: {status}"
    )


def generate_alerts(db):

    employees = db.query(Employee).all()
    alerts_created = []

    for emp in employees:

        # Get active tasks
        tasks = db.query(Task).filter(
            Task.assigned_to == emp.id,
            Task.status == "active"
        ).all()

        # Step 1 — Calculate CLI
        cli_data = calculate_cli(emp, tasks)

        # Step 2 — ML Prediction
        ml_result = predict_overload(
            cognitive_load      = cli_data["cognitive_load"],
            capability_score    = emp.capability_score,
            performance_rating  = emp.performance_rating,
            delay_history_score = emp.delay_history_score,
            active_task_count   = cli_data["active_tasks"],
            average_complexity  = cli_data["average_complexity"],
            emergency_tasks     = cli_data["emergency_tasks"]
        )

        risk_level = ml_result["risk_level"]
        prediction = ml_result["prediction"]

        # Step 3 — Only alert if Moderate or High Risk
        # FIX: If risk dropped to 0, delete any stale old alerts for this employee
        if risk_level == 0:
            db.query(Alert).filter(
                Alert.employee_id == emp.id
            ).delete()
            db.commit()

        if risk_level >= 1:

            # ✅ DELETE ALL old alerts for this employee first
            # (previously used .first() which only deleted one row,
            #  causing duplicates to accumulate on repeated Generate clicks)
            db.query(Alert).filter(
                Alert.employee_id == emp.id
            ).delete()
            db.commit()

            # Create fresh alert
            new_alert = Alert(
                employee_id = emp.id,
                message     = get_message(
                                emp.name,
                                cli_data["status"],
                                cli_data["cognitive_load"]
                              ),
                risk_level  = prediction,
                suggestion  = get_suggestion(risk_level)
            )

            db.add(new_alert)
            db.commit()
            db.refresh(new_alert)

            alerts_created.append({
                "employee_id"   : emp.id,
                "employee_name" : emp.name,
                "risk_level"    : prediction,
                "cognitive_load": cli_data["cognitive_load"],
                "suggestion"    : get_suggestion(risk_level)
            })

    return alerts_created