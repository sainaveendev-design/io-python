# cognitive_load_engine.py

from datetime import date

def calculate_cli(employee, tasks):
    """
    CLI = Cognitive Load Index
    Uses: task count, complexity, emergency, 
          deadline pressure, delay_history, performance_rating
    Returns score 0–100 and status
    """

    active_task_count = len(tasks)

    if active_task_count == 0:
        return {
            "active_tasks": 0,
            "average_complexity": 0,
            "emergency_tasks": 0,
            "deadline_pressure": 0,
            "cognitive_load": 0,
            "status": "Low Load"
        }

    # --- Factor 1: Task Count ---
    task_factor = active_task_count * 10

    # --- Factor 2: Average Complexity ---
    avg_complexity = sum(t.complexity for t in tasks) / active_task_count
    complexity_factor = avg_complexity * 6

    # --- Factor 3: Emergency Tasks ---
    emergency_count = sum(1 for t in tasks if t.emergency_flag)
    emergency_factor = emergency_count * 8

    # --- Factor 4: Deadline Pressure ---
    today = date.today()
    deadline_pressure = 0
    for task in tasks:
        if task.deadline:
            days_left = (task.deadline - today).days
            if days_left <= 1:
                deadline_pressure += 15
            elif days_left <= 3:
                deadline_pressure += 10
            elif days_left <= 7:
                deadline_pressure += 5

    # --- Factor 5: Delay History (from Employee) ---
    # Higher delay history = higher load risk
    delay_factor = employee.delay_history_score * 5

    # --- Factor 6: Performance Penalty ---
    # Low performance rating = harder time handling load
    performance_penalty = (10 - employee.performance_rating) * 2

    # --- Final CLI Score ---
    load_score = (
        task_factor +
        complexity_factor +
        emergency_factor +
        deadline_pressure +
        delay_factor +
        performance_penalty
    )

    load_score = min(round(load_score, 2), 100)

    # --- Status ---
    if load_score >= 80:
        status = "High Load Risk ⚠"
    elif load_score >= 50:
        status = "Moderate Load"
    else:
        status = "Low Load"

    return {
        "active_tasks": active_task_count,
        "average_complexity": round(avg_complexity, 2),
        "emergency_tasks": emergency_count,
        "deadline_pressure": round(deadline_pressure, 2),
        "cognitive_load": load_score,
        "status": status
    }