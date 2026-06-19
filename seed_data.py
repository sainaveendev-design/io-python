# seed_data.py
# ═══════════════════════════════════════════════════════════════════════════════
#  TASKIQ FULL SEED — Managers + Projects + 30 Employees with Login
# ═══════════════════════════════════════════════════════════════════════════════

import sys
sys.path.append(".")

from database import SessionLocal, engine, Base
from models import Employee, Task, ReassignHistory, Alert, PerformanceHistory, Manager, Project, ProjectMember
from datetime import date, timedelta

Base.metadata.create_all(bind=engine)
db = SessionLocal()

today = date.today()

# ─── Clear all old data ──────────────────────────────────────────────────────
print("Clearing old data...")
db.query(Alert).delete()
db.query(ReassignHistory).delete()
db.query(PerformanceHistory).delete()
db.query(ProjectMember).delete()
db.query(Task).delete()
db.query(Project).delete()
db.query(Employee).delete()
db.query(Manager).delete()
db.commit()

# ─── Seed Managers ───────────────────────────────────────────────────────────
print("Adding managers...")

managers_data = [
    ("Ravi Kumar",    "manager1", "pass123"),
    ("Preethi Menon", "manager2", "pass123"),
    ("Suresh Babu",   "manager3", "pass123"),
]

mgr_objects = []
for name, userid, password in managers_data:
    m = Manager(name=name, userid=userid, password=password)
    db.add(m)
    mgr_objects.append(m)

db.commit()
for m in mgr_objects:
    db.refresh(m)

print(f"✅ {len(mgr_objects)} managers added!")
print("   Login credentials:")
for m in mgr_objects:
    print(f"   Manager: {m.name} | userid: {m.userid} | password: pass123")

# ─── Role-specific task name pools ───────────────────────────────────────────
task_names = {
    "Developer": {
        "A": ["Build Payment Gateway Module",    "Build Notification Service",      "Build Admin Dashboard Backend"],
        "B": ["Develop REST API Endpoints",       "Develop User Profile APIs",        "Develop Search & Filter APIs"],
        "C": ["Fix Critical Auth Vulnerability",  "Fix Critical Data Sync Bug",       "Fix Critical Production Error"],
        "D": ["Code Review & Refactoring Sprint", "Write Unit Test Coverage",         "Integrate Third-party SDK"],
        "E": ["Update API Documentation",         "Cleanup Legacy Codebase",          "Minor Backend Optimisation"],
        "F": ["Fix Minor UI Styling Issues",      "Update Project README",            "Log Monitoring Cleanup"],
    },
    "Designer": {
        "A": ["Redesign Product Dashboard UI",    "Redesign Onboarding Flow",         "Redesign Settings & Profile Page"],
        "B": ["Create Mobile App Wireframes",     "Create Component Library",         "Create UX Flow Diagrams"],
        "C": ["Update Navigation Prototypes",     "Fix UI Inconsistencies Report",    "Update Interaction Designs"],
        "D": ["Design Marketing Email Templates", "Design Feature Announcement",      "Design Newsletter Layout"],
        "E": ["Create Social Media Graphics",     "Update Product Icon Set",          "Create Blog Post Visuals"],
        "F": ["Update Brand Style Guide",         "Minor Colour Palette Fixes",       "Update Typography Standards"],
    },
    "Tester": {
        "A": ["Full Regression Testing Suite",    "End-to-End Test Automation",       "Cross-browser Testing Suite"],
        "B": ["Performance Testing for API",      "Load Testing for Dashboard",       "Stress Testing Data Pipeline"],
        "C": ["Security Vulnerability Scan",      "Fix Failing Critical Test Cases",  "Urgent Production Bug Verify"],
        "D": ["Write Automated Test Cases",       "Update Test Plan Document",        "Functional Testing Module B"],
        "E": ["Review & Update Test Plan",        "Smoke Testing Checklist",          "Exploratory Testing Notes"],
        "F": ["Smoke Testing for Release",        "Post-release Sanity Check",        "Regression Notes Update"],
    },
    "Data Analyst": {
        "A": ["Build Customer Churn Model",       "Build Revenue Forecast Model",     "Build Retention Analysis Model"],
        "B": ["Q3 Revenue & KPI Dashboard",       "Monthly Active Users Report",      "Sales Pipeline Analytics Report"],
        "C": ["Prepare Monthly Analytics Report", "Compile Executive Summary Report", "Prepare Board-level Data Pack"],
        "D": ["Data Cleaning & Validation",       "Database Audit & Cleanup",         "ETL Pipeline Review"],
        "E": ["Update Sales Forecasting Sheet",   "Refresh Weekly Metrics Sheet",     "Update KPI Tracker Template"],
        "F": ["Create Weekly Data Summary",       "Automate Daily Report Emails",     "Compile Ops Dashboard Summary"],
    },
    "DevOps": {
        "A": ["Kubernetes Cluster Migration",     "Cloud Infrastructure Upgrade",     "Multi-region Deployment Setup"],
        "B": ["CI/CD Pipeline Optimisation",      "Build Deployment Automation",      "Refactor Jenkins Pipelines"],
        "C": ["Fix Critical Production Outage",   "Emergency Database Recovery",      "Resolve Critical Server Alert"],
        "D": ["Update Monitoring & Alerts Setup", "Set Up Grafana Dashboards",        "Configure Log Aggregation"],
        "E": ["Docker Image Maintenance",         "Container Registry Cleanup",       "Update Dependency Versions"],
        "F": ["Routine Server Health Check",      "Infrastructure Cost Review",       "Backup & Recovery Audit"],
    },
}

# ─── Employee config ──────────────────────────────────────────────────────────
#  (name, role, capability, performance, delay, tier, variant, userid, password)

employees_config = [
    # DEVELOPERS (8)
    ("Arjun Sharma",    "Developer", 7.0, 7.5, 2.0, "overloaded", 0, "emp01", "emp123"),
    ("Priya Nair",      "Developer", 7.0, 7.5, 2.0, "overloaded", 1, "emp02", "emp123"),
    ("Rahul Verma",     "Developer", 7.0, 7.5, 2.0, "overloaded", 2, "emp03", "emp123"),
    ("Pooja Reddy",     "Developer", 9.0, 9.0, 0.5, "skillmatch", 0, "emp04", "emp123"),
    ("Naveen Raj",      "Developer", 9.0, 9.0, 0.5, "skillmatch", 1, "emp05", "emp123"),
    ("Sangeetha Rao",   "Developer", 9.0, 9.0, 0.5, "skillmatch", 2, "emp06", "emp123"),
    ("Deepak Nambiar",  "Developer", 8.5, 9.0, 0.5, "moderate",   0, "emp07", "emp123"),
    ("Bhavana Suresh",  "Developer", 8.5, 9.0, 0.5, "moderate",   1, "emp08", "emp123"),
    # DESIGNERS (6)
    ("Sneha Pillai",       "Designer", 7.0, 7.5, 2.0, "overloaded", 0, "emp09", "emp123"),
    ("Karthik Rajan",      "Designer", 7.0, 7.5, 2.0, "overloaded", 1, "emp10", "emp123"),
    ("Anitha Subramanian", "Designer", 9.0, 9.0, 0.5, "skillmatch", 0, "emp11", "emp123"),
    ("Kavitha Sundaram",   "Designer", 9.0, 9.0, 0.5, "skillmatch", 1, "emp12", "emp123"),
    ("Ravi Shankar",       "Designer", 8.5, 9.0, 0.5, "moderate",   0, "emp13", "emp123"),
    ("Nithya Krishnan",    "Designer", 8.5, 9.0, 0.5, "moderate",   1, "emp14", "emp123"),
    # TESTERS (6)
    ("Divya Menon",    "Tester", 7.0, 7.5, 2.0, "overloaded", 0, "emp15", "emp123"),
    ("Arun Kumar",     "Tester", 7.0, 7.5, 2.0, "overloaded", 1, "emp16", "emp123"),
    ("Ganesh Murthy",  "Tester", 9.0, 9.0, 0.5, "skillmatch", 0, "emp17", "emp123"),
    ("Rajesh Patel",   "Tester", 9.0, 9.0, 0.5, "skillmatch", 1, "emp18", "emp123"),
    ("Dinesh Chandran","Tester", 8.5, 9.0, 0.5, "moderate",   0, "emp19", "emp123"),
    ("Swathi Rajan",   "Tester", 8.5, 9.0, 0.5, "moderate",   1, "emp20", "emp123"),
    # DATA ANALYSTS (5)
    ("Meena Iyer",    "Data Analyst", 7.0, 7.5, 2.0, "overloaded", 0, "emp21", "emp123"),
    ("Suresh Balaji", "Data Analyst", 7.0, 7.5, 2.0, "overloaded", 1, "emp22", "emp123"),
    ("Rekha Balaji",  "Data Analyst", 9.0, 9.0, 0.5, "skillmatch", 0, "emp23", "emp123"),
    ("Shalini Mohan", "Data Analyst", 9.0, 9.0, 0.5, "skillmatch", 1, "emp24", "emp123"),
    ("Kiran Varma",   "Data Analyst", 8.5, 9.0, 0.5, "moderate",   0, "emp25", "emp123"),
    # DEVOPS (5)
    ("Lakshmi Krishnan", "DevOps", 7.0, 7.5, 2.0, "overloaded", 0, "emp26", "emp123"),
    ("Vijay Anand",      "DevOps", 9.0, 9.0, 0.5, "skillmatch", 0, "emp27", "emp123"),
    ("Manoj Pillai",     "DevOps", 8.5, 9.0, 0.5, "moderate",   0, "emp28", "emp123"),
    ("Harish Natarajan", "DevOps", 8.5, 9.0, 0.5, "moderate",   1, "emp29", "emp123"),
    ("Prasad Iyer",      "DevOps", 8.5, 9.0, 0.5, "moderate",   2, "emp30", "emp123"),
]

# ─── Add employees ────────────────────────────────────────────────────────────
print("Adding 30 employees...")
emp_objects = []

for name, role, capability, performance, delay, tier, variant, userid, password in employees_config:
    emp = Employee(
        name=name,
        role=role,
        userid=userid,
        password=password,
        capability_score=capability,
        performance_rating=performance,
        delay_history_score=delay
    )
    db.add(emp)
    emp_objects.append((emp, role, tier, variant))

db.commit()
for item in emp_objects:
    db.refresh(item[0])

print(f"✅ {len(emp_objects)} employees added! (All login: password = emp123)")

# ─── Seed Projects ────────────────────────────────────────────────────────────
print("Adding projects...")

projects_data = [
    # (name, description, manager_index)
    ("E-Commerce Platform Rebuild",    "Full stack revamp of the e-commerce site",          0),
    ("Mobile App v2.0",                "New Flutter-based mobile application",              0),
    ("AI Analytics Dashboard",         "ML-powered business intelligence dashboard",        0),
    ("DevOps Infrastructure Upgrade",  "Kubernetes migration and CI/CD revamp",            0),
    ("Customer Portal Redesign",       "UX overhaul of the customer-facing portal",        1),
    ("Data Pipeline Automation",       "ETL pipeline modernisation project",               1),
    ("Security Audit & Hardening",     "Full security review and vulnerability fixes",     1),
    ("Marketing Analytics Suite",      "Analytics tools for the marketing team",           2),
    ("Internal HR Tool",               "Employee management internal web app",             2),
    ("QA Automation Framework",        "End-to-end test automation platform",              2),
]

proj_objects = []
for name, description, mgr_idx in projects_data:
    p = Project(
        name=name,
        description=description,
        manager_id=mgr_objects[mgr_idx].id,
        status="active"
    )
    db.add(p)
    proj_objects.append(p)

db.commit()
for p in proj_objects:
    db.refresh(p)

print(f"✅ {len(proj_objects)} projects added!")

# ─── Assign Project Members (8–10 per project) ───────────────────────────────
print("Assigning members to projects...")

project_members_map = {
    0: [0,1,2,3,4,5,6,7],           # E-Commerce: 8 devs
    1: [0,1,8,9,10,11,14,15,16],    # Mobile App: 9 (devs+designers+testers)
    2: [2,3,20,21,22,23,24,6,7],    # AI Dashboard: 9 (devs+analysts)
    3: [25,26,27,28,29,4,5,6],      # DevOps: 8
    4: [8,9,10,11,12,13,14,15],     # Customer Portal: 8 (designers+testers)
    5: [20,21,22,23,24,25,6,7],     # Data Pipeline: 8
    6: [14,15,16,17,18,19,25,26],   # Security: 8 (testers+devops)
    7: [20,21,22,23,8,9,18,19],     # Marketing: 8
    8: [0,7,8,12,17,20,27,28],      # HR Tool: 8
    9: [14,15,16,17,18,19,1,2],     # QA Framework: 8 (testers+devs)
}

membership_count = 0
for proj_idx, emp_indices in project_members_map.items():
    proj = proj_objects[proj_idx]
    for emp_idx in emp_indices:
        emp_obj = emp_objects[emp_idx][0]
        m = ProjectMember(
            project_id=proj.id,
            employee_id=emp_obj.id,
            role=emp_obj.role
        )
        db.add(m)
        membership_count += 1

db.commit()
print(f"✅ {membership_count} project memberships created!")

# ─── Assign tasks ─────────────────────────────────────────────────────────────
# FIX: Each task rotates across the employee's projects instead of always
#      picking the first membership. This ensures tasks are spread across
#      different projects/managers and not all pinned to one manager.
print("Assigning tasks...")
task_count = 0

for emp, role, tier, variant in emp_objects:
    pool = task_names[role]
    v = variant

    if tier == "overloaded":
        tasks_to_assign = [
            (pool["A"][v % len(pool["A"])], 7.0, today + timedelta(days=15), False),
            (pool["B"][v % len(pool["B"])], 6.0, today + timedelta(days=10), False),
            (pool["C"][v % len(pool["C"])], 4.0, today + timedelta(days=5),  False),
        ]
    elif tier == "skillmatch":
        tasks_to_assign = [
            (pool["F"][v % len(pool["F"])], 4.0, today + timedelta(days=20), False),
        ]
    else:  # moderate
        tasks_to_assign = [
            (pool["D"][v % len(pool["D"])], 5.0, today + timedelta(days=18), False),
            (pool["E"][v % len(pool["E"])], 4.0, today + timedelta(days=22), False),
        ]

    # ✅ FIX: Fetch ALL memberships for this employee and rotate through them
    #    so each task gets its own project — not all tasks stuck to project[0]
    memberships = db.query(ProjectMember).filter(
        ProjectMember.employee_id == emp.id
    ).all()

    for i, (title, complexity, deadline, emergency) in enumerate(tasks_to_assign):
        # Rotate project per task using index
        proj_id = memberships[i % len(memberships)].project_id if memberships else None

        task = Task(
            title=title,
            complexity=complexity,
            deadline=deadline,
            emergency_flag=emergency,
            status="active",
            assigned_to=emp.id,
            project_id=proj_id
        )
        db.add(task)
        task_count += 1

db.commit()
print(f"✅ {task_count} tasks assigned!")

# ─── Summary ─────────────────────────────────────────────────────────────────
print()
print("=" * 72)
print("  TASKIQ SEED COMPLETE")
print("=" * 72)
print()
print("  MANAGER LOGINS:")
for m in mgr_objects:
    print(f"  userid: {m.userid:<12}  password: pass123  → {m.name}")
print()
print("  EMPLOYEE LOGINS (sample):")
for emp, role, tier, variant in emp_objects[:5]:
    print(f"  userid: {emp.userid:<8}  password: emp123  → {emp.name} ({role})")
print("  ... emp06 to emp30 — all password: emp123")
print()
print("  PROJECTS:")
for i, p in enumerate(proj_objects):
    mgr = mgr_objects[projects_data[i][2]]
    print(f"  [{p.id}] {p.name:<38} → Manager: {mgr.name}")
print()
print("  Open http://127.0.0.1:8000 — Login with credentials above!")
print("=" * 72)

db.close()