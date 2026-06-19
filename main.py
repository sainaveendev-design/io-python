# main.py

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import date
from typing import Optional
from pydantic import BaseModel, field_validator
import hashlib
import os

from database import engine, Base
from dependencies import get_db
from models import (
    Manager, Employee, Task, Project,
    ProjectMember, Alert, ReassignHistory, PerformanceHistory
)
from cognitive_load_engine import calculate_cli
from alert_engine import generate_alerts
from optimizer import get_ranked_candidates, find_best_candidate
from smart_analysis import analyse_smart_workers, analyse_single_employee

# ── Create all tables on startup ───────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TaskIQ API",
    version="3.0",
    description="Cognitive Load & Task Management API",
)

# ── CORS ───────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve frontend ─────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def serve_frontend():
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Index.html")
    return FileResponse(html_path)


# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def hash_password(password: str) -> str:
    """SHA-256 hash for passwords (use bcrypt in production)."""
    return hashlib.sha256(password.encode()).hexdigest()

def get_employee_or_404(emp_id: int, db: Session) -> Employee:
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return emp

def get_task_or_404(task_id: int, db: Session) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task

def get_active_tasks(emp_id: int, db: Session):
    return db.query(Task).filter(
        Task.assigned_to == emp_id,
        Task.status == "active"
    ).all()


# ══════════════════════════════════════════════════════════════════════════════
#  PYDANTIC SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class LoginRequest(BaseModel):
    userid: str
    password: str

    @field_validator("userid", "password")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Field must not be empty")
        return v

class EmployeeCreate(BaseModel):
    name: str
    role: str
    userid: Optional[str] = None
    password: Optional[str] = None
    capability_score: float = 7.0
    performance_rating: float = 7.0
    delay_history_score: float = 2.0

    @field_validator("capability_score", "performance_rating")
    @classmethod
    def score_range(cls, v: float) -> float:
        if not (0 <= v <= 10):
            raise ValueError("Score must be between 0 and 10")
        return v

    @field_validator("delay_history_score")
    @classmethod
    def delay_range(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Delay history score must be >= 0")
        return v

class TaskCreate(BaseModel):
    title: str
    complexity: float
    assigned_to: int
    status: str = "active"
    emergency_flag: bool = False
    deadline: Optional[date] = None
    project_id: Optional[int] = None

    @field_validator("complexity")
    @classmethod
    def complexity_range(cls, v: float) -> float:
        if not (0 <= v <= 10):
            raise ValueError("Complexity must be between 0 and 10")
        return v

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        allowed = {"active", "completed", "pending", "cancelled"}
        if v not in allowed:
            raise ValueError(f"Status must be one of {allowed}")
        return v

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    manager_id: int
    status: str = "active"

class ProjectMemberAdd(BaseModel):
    employee_id: int
    role: Optional[str] = None

class ReassignRequest(BaseModel):
    task_id: int
    from_emp_id: int
    to_emp_id: int
    note: Optional[str] = None

    @field_validator("to_emp_id")
    @classmethod
    def different_employees(cls, v: int, info) -> int:
        if "from_emp_id" in info.data and v == info.data["from_emp_id"]:
            raise ValueError("Cannot reassign task to the same employee")
        return v


# ══════════════════════════════════════════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════════════════════════════════════════

def verify_password(stored: str, provided: str) -> bool:
    """Accept both plain-text (legacy seed data) and SHA-256 hashed passwords."""
    return stored == provided or stored == hash_password(provided)

@app.post("/login/manager/", tags=["Auth"])
def login_manager(req: LoginRequest, db: Session = Depends(get_db)):
    mgr = db.query(Manager).filter(Manager.userid == req.userid).first()
    if not mgr or not verify_password(mgr.password, req.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    return {
        "id": mgr.id,
        "name": mgr.name,
        "userid": mgr.userid,
        "role": "manager"
    }

@app.post("/login/employee/", tags=["Auth"])
def login_employee(req: LoginRequest, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.userid == req.userid).first()
    if not emp or not verify_password(emp.password, req.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    return {
        "id": emp.id,
        "name": emp.name,
        "userid": emp.userid,
        "role": "employee",
        "emp_role": emp.role
    }


# ══════════════════════════════════════════════════════════════════════════════
#  EMPLOYEES
# ══════════════════════════════════════════════════════════════════════════════

def _serialize_employee(e: Employee) -> dict:
    return {
        "id": e.id,
        "name": e.name,
        "role": e.role,
        "userid": e.userid,
        "capability_score": e.capability_score,
        "performance_rating": e.performance_rating,
        "delay_history_score": e.delay_history_score,
    }

@app.get("/employees/", tags=["Employees"])
def get_all_employees(db: Session = Depends(get_db)):
    return [_serialize_employee(e) for e in db.query(Employee).all()]

@app.post("/employees/", status_code=status.HTTP_201_CREATED, tags=["Employees"])
def create_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    # Check duplicate userid
    if data.userid:
        existing = db.query(Employee).filter(Employee.userid == data.userid).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An employee with this userid already exists"
            )
    emp = Employee(
        name=data.name,
        role=data.role,
        userid=data.userid,
        password=hash_password(data.password) if data.password else None,
        capability_score=data.capability_score,
        performance_rating=data.performance_rating,
        delay_history_score=data.delay_history_score,
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return {"id": emp.id, "name": emp.name, "role": emp.role}

@app.get("/employees/{emp_id}", tags=["Employees"])
def get_employee(emp_id: int, db: Session = Depends(get_db)):
    return _serialize_employee(get_employee_or_404(emp_id, db))


# ══════════════════════════════════════════════════════════════════════════════
#  COGNITIVE LOAD
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/cognitive_load/{emp_id}", tags=["Cognitive Load"])
def get_cognitive_load(emp_id: int, db: Session = Depends(get_db)):
    emp = get_employee_or_404(emp_id, db)
    tasks = get_active_tasks(emp_id, db)
    return calculate_cli(emp, tasks)


# ══════════════════════════════════════════════════════════════════════════════
#  TASKS
# ══════════════════════════════════════════════════════════════════════════════

def _serialize_task(t: Task) -> dict:
    return {
        "id": t.id,
        "title": t.title,
        "complexity": t.complexity,
        "status": t.status,
        "emergency_flag": t.emergency_flag,
        "deadline": str(t.deadline) if t.deadline else None,
        "assigned_to": t.assigned_to,
        "project_id": t.project_id,
    }

@app.get("/tasks/", tags=["Tasks"])
def get_all_tasks(db: Session = Depends(get_db)):
    return [_serialize_task(t) for t in db.query(Task).all()]

@app.post("/tasks/", status_code=status.HTTP_201_CREATED, tags=["Tasks"])
def create_task(data: TaskCreate, db: Session = Depends(get_db)):
    # Validate employee exists
    get_employee_or_404(data.assigned_to, db)
    task = Task(
        title=data.title,
        complexity=data.complexity,
        assigned_to=data.assigned_to,
        status=data.status,
        emergency_flag=data.emergency_flag,
        deadline=data.deadline,
        project_id=data.project_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"id": task.id, "title": task.title, "assigned_to": task.assigned_to}

@app.get("/tasks/employee/{emp_id}", tags=["Tasks"])
def get_tasks_by_employee(emp_id: int, db: Session = Depends(get_db)):
    get_employee_or_404(emp_id, db)  # Validate employee exists
    tasks = db.query(Task).filter(Task.assigned_to == emp_id).all()
    return [_serialize_task(t) for t in tasks]


# ══════════════════════════════════════════════════════════════════════════════
#  PROJECTS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/manager/{manager_id}/projects/", tags=["Projects"])
def get_manager_projects(manager_id: int, db: Session = Depends(get_db)):
    # Validate manager exists
    mgr = db.query(Manager).filter(Manager.id == manager_id).first()
    if not mgr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manager not found")
    projects = db.query(Project).filter(Project.manager_id == manager_id).all()
    result = []
    for p in projects:
        member_count = db.query(ProjectMember).filter(ProjectMember.project_id == p.id).count()
        result.append({
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "status": p.status,
            "manager_id": p.manager_id,
            "member_count": member_count,
        })
    return result

@app.post("/projects/", status_code=status.HTTP_201_CREATED, tags=["Projects"])
def create_project(data: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(
        name=data.name,
        description=data.description,
        manager_id=data.manager_id,
        status=data.status,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return {"id": project.id, "name": project.name}

@app.get("/projects/{project_id}/members/", tags=["Projects"])
def get_project_members(project_id: int, db: Session = Depends(get_db)):
    # Validate project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    memberships = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id
    ).all()
    result = []
    for m in memberships:
        emp = db.query(Employee).filter(Employee.id == m.employee_id).first()
        if emp:
            cli = calculate_cli(emp, get_active_tasks(emp.id, db))
            result.append({
                "id": emp.id,
                "name": emp.name,
                "role": emp.role,
                "project_role": m.role,
                "cognitive_load": cli["cognitive_load"],
                "status": cli["status"],
                "active_tasks": cli["active_tasks"],
            })
    return result

@app.post("/projects/{project_id}/members/", status_code=status.HTTP_201_CREATED, tags=["Projects"])
def add_project_member(project_id: int, data: ProjectMemberAdd, db: Session = Depends(get_db)):
    # Validate project and employee exist
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    get_employee_or_404(data.employee_id, db)

    existing = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.employee_id == data.employee_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Employee already in project"
        )
    member = ProjectMember(
        project_id=project_id,
        employee_id=data.employee_id,
        role=data.role
    )
    db.add(member)
    db.commit()
    return {"message": "Member added successfully"}

@app.get("/employee/{emp_id}/projects/", tags=["Projects"])
def get_employee_projects(emp_id: int, db: Session = Depends(get_db)):
    get_employee_or_404(emp_id, db)
    memberships = db.query(ProjectMember).filter(
        ProjectMember.employee_id == emp_id
    ).all()
    result = []
    for m in memberships:
        p = db.query(Project).filter(Project.id == m.project_id).first()
        if p:
            result.append({
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "status": p.status,
                "role_in_project": m.role,
            })
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  DASHBOARD SUMMARY  (replaces 30 individual /cognitive_load/ calls)
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/dashboard/summary/", tags=["Dashboard"])
def get_dashboard_summary(manager_id: int, db: Session = Depends(get_db)):
    # ✅ FIX: Only fetch employees belonging to THIS manager's projects.
    #    Old code fetched ALL employees, so every manager saw the same data.

    # Step 1 — Get this manager's projects
    mgr_project_objs = db.query(Project).filter(Project.manager_id == manager_id).all()
    mgr_project_ids  = [p.id for p in mgr_project_objs]

    # Step 2 — Get unique employee IDs who are members of those projects
    if mgr_project_ids:
        memberships = db.query(ProjectMember).filter(
            ProjectMember.project_id.in_(mgr_project_ids)
        ).all()
        employee_ids = list({m.employee_id for m in memberships})  # deduplicate
        employees    = db.query(Employee).filter(Employee.id.in_(employee_ids)).all()
    else:
        employees    = []
        employee_ids = []

    # Step 3 — Active tasks scoped to these employees only
    active_tasks = db.query(Task).filter(
        Task.status      == "active",
        Task.assigned_to.in_(employee_ids)
    ).all() if employee_ids else []

    # Step 4 — Per-employee CLI in one pass
    chart_data = []
    at_risk    = []
    total_load = 0

    for emp in employees:
        emp_tasks = [t for t in active_tasks if t.assigned_to == emp.id]
        cli  = calculate_cli(emp, emp_tasks)
        load = cli["cognitive_load"]
        total_load += load
        chart_data.append({
            "id":             emp.id,
            "name":           emp.name,
            "cognitive_load": load,
            "status":         cli["status"],
        })
        if load >= 80:
            at_risk.append({
                "employee_id": emp.id,
                "name":        emp.name,
                "role":        emp.role,
                "load":        load,
                "status":      cli["status"],
            })

    avg_cli = round(total_load / len(employees), 1) if employees else 0

    return {
        "total_employees": len(employees),
        "active_tasks":    len(active_tasks),
        "high_risk_count": len(at_risk),
        "avg_cli":         avg_cli,
        "my_projects":     len(mgr_project_objs),
        "chart_data":      chart_data,
        "at_risk":         at_risk,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  ALERTS
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/generate_alerts/", tags=["Alerts"])
def run_generate_alerts(db: Session = Depends(get_db)):
    return generate_alerts(db)

@app.get("/alerts/employee/{emp_id}", tags=["Alerts"])
def get_alerts_for_employee(emp_id: int, db: Session = Depends(get_db)):
    get_employee_or_404(emp_id, db)
    alerts = db.query(Alert).filter(Alert.employee_id == emp_id).all()
    return [
        {
            "id": a.id,
            "employee_id": a.employee_id,
            "message": a.message,
            "risk_level": a.risk_level,
            "suggestion": a.suggestion,
        }
        for a in alerts
    ]

@app.get("/overall_risk/", tags=["Alerts"])
def get_overall_risk(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    at_risk = []
    for emp in employees:
        tasks = get_active_tasks(emp.id, db)
        cli = calculate_cli(emp, tasks)
        if cli["cognitive_load"] >= 80:
            at_risk.append({
                "employee_id": emp.id,
                "name": emp.name,
                "role": emp.role,
                "load": cli["cognitive_load"],
                "status": cli["status"],
            })
    return at_risk


# ══════════════════════════════════════════════════════════════════════════════
#  OPTIMIZER
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/optimizer/candidates/{emp_id}", tags=["Optimizer"])
def optimizer_candidates(emp_id: int, db: Session = Depends(get_db)):
    get_employee_or_404(emp_id, db)
    result = get_ranked_candidates(emp_id, db)
    if "error" in result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result["error"])
    return result

@app.get("/optimizer/smart/{emp_id}", tags=["Optimizer"])
def optimizer_smart(emp_id: int, db: Session = Depends(get_db)):
    get_employee_or_404(emp_id, db)
    result = find_best_candidate(emp_id, db)
    if "error" in result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=result["error"])
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  REASSIGN
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/do_reassign/", tags=["Reassign"])
def do_reassign(req: ReassignRequest, db: Session = Depends(get_db)):
    task     = get_task_or_404(req.task_id, db)
    from_emp = get_employee_or_404(req.from_emp_id, db)
    to_emp   = get_employee_or_404(req.to_emp_id, db)

    # Validate the task is currently assigned to from_emp
    if task.assigned_to != req.from_emp_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task is not currently assigned to employee {req.from_emp_id}"
        )

    # Reassign
    task.assigned_to = req.to_emp_id
    db.commit()

    # Log history
    history = ReassignHistory(
        task_id          = task.id,
        task_title       = task.title,
        from_employee_id = req.from_emp_id,
        from_name        = from_emp.name,
        to_employee_id   = req.to_emp_id,
        to_name          = to_emp.name,
        reassigned_at    = date.today(),
        note             = req.note,
    )
    db.add(history)
    db.commit()

    from_cli = calculate_cli(from_emp, get_active_tasks(req.from_emp_id, db))
    to_cli   = calculate_cli(to_emp,   get_active_tasks(req.to_emp_id,   db))

    return {
        "message":       f"Task '{task.title}' reassigned from {from_emp.name} to {to_emp.name}",
        "from_employee": {"name": from_emp.name, "new_cli": from_cli},
        "to_employee":   {"name": to_emp.name,   "new_cli": to_cli},
    }

@app.get("/reassign_history/", tags=["Reassign"])
def get_reassign_history(db: Session = Depends(get_db)):
    records = db.query(ReassignHistory).order_by(ReassignHistory.id.desc()).all()
    return [
        {
            "id":               r.id,
            "task_id":          r.task_id,
            "task_title":       r.task_title,
            "from_employee_id": r.from_employee_id,
            "from_name":        r.from_name,
            "to_employee_id":   r.to_employee_id,
            "to_name":          r.to_name,
            "reassigned_at":    str(r.reassigned_at),
            "note":             r.note,
        }
        for r in records
    ]


# ══════════════════════════════════════════════════════════════════════════════
#  ASSIGN TASK (project-aware)
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/assign_task/", status_code=status.HTTP_201_CREATED, tags=["Tasks"])
def assign_task(data: TaskCreate, db: Session = Depends(get_db)):
    emp = get_employee_or_404(data.assigned_to, db)  # Guard: employee must exist

    if data.project_id:
        project = db.query(Project).filter(Project.id == data.project_id).first()
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found"
            )
        membership = db.query(ProjectMember).filter(
            ProjectMember.project_id  == data.project_id,
            ProjectMember.employee_id == data.assigned_to
        ).first()
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Employee is not a member of this project"
            )

    task = Task(
        title          = data.title,
        complexity     = data.complexity,
        assigned_to    = data.assigned_to,
        status         = data.status,
        emergency_flag = data.emergency_flag,
        deadline       = data.deadline,
        project_id     = data.project_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    active_tasks = get_active_tasks(data.assigned_to, db)
    cli = calculate_cli(emp, active_tasks)

    return {
        "message":     f"Task assigned to {emp.name} successfully",
        "task_id":     task.id,
        "task_title":  task.title,
        "assigned_to": emp.name,
        "new_cli":     cli["cognitive_load"],
        "new_status":  cli["status"],
    }

# ══════════════════════════════════════════════════════════════════════════════
#  SMART EMPLOYEE ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/smart_analysis/leaderboard/", tags=["Smart Analysis"])
def smart_worker_leaderboard(db: Session = Depends(get_db)):
    """
    Returns full smart worker leaderboard ranked by smart score.
    Includes top performer, team summary, badges, and insights.
    """
    result = analyse_smart_workers(db)
    return result


@app.get("/smart_analysis/top_worker/", tags=["Smart Analysis"])
def get_top_smart_worker(db: Session = Depends(get_db)):
    """
    Returns only the #1 top smart worker with full details.
    """
    result = analyse_smart_workers(db)
    if "top_smart_worker" not in result or not result["top_smart_worker"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No employees found"
        )
    return result["top_smart_worker"]


@app.get("/smart_analysis/employee/{emp_id}", tags=["Smart Analysis"])
def smart_analysis_single(emp_id: int, db: Session = Depends(get_db)):
    """
    Detailed smart analysis for a single employee.
    Shows smart score, badge, insight, task breakdown.
    """
    get_employee_or_404(emp_id, db)
    result = analyse_single_employee(emp_id, db)
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result["error"]
        )
    return result


@app.get("/smart_analysis/team_summary/", tags=["Smart Analysis"])
def smart_team_summary(db: Session = Depends(get_db)):
    """
    Returns team-level smart work summary:
    avg smart score, underutilized employees, overloaded count, total completed tasks.
    """
    result = analyse_smart_workers(db)
    return result.get("team_summary", {})


@app.get("/smart_analysis/underutilized/", tags=["Smart Analysis"])
def get_underutilized_employees(db: Session = Depends(get_db)):
    """
    Returns employees with low cognitive load and few active tasks.
    These employees can take on more work.
    """
    result   = analyse_smart_workers(db)
    summary  = result.get("team_summary", {})
    under    = summary.get("underutilized_employees", [])

    if not under:
        return {"message": "No underutilized employees found. Team is well balanced ✅", "employees": []}

    return {
        "message"  : f"{len(under)} employee(s) are underutilized and can take more tasks",
        "employees": under
    }