# models.py

from sqlalchemy import Column, Integer, String, Float, Boolean, Date, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


# ----------------------
# Manager Table
# ----------------------
class Manager(Base):
    __tablename__ = "managers"

    id       = Column(Integer, primary_key=True, index=True)
    name     = Column(String, nullable=False)
    userid   = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)

    projects = relationship("Project", back_populates="manager")


# ----------------------
# Employee Table
# ----------------------
class Employee(Base):
    __tablename__ = "employees"

    id                  = Column(Integer, primary_key=True, index=True)
    name                = Column(String, nullable=False)
    role                = Column(String)
    userid              = Column(String, unique=True, nullable=True)
    password            = Column(String, nullable=True)
    capability_score    = Column(Float)
    performance_rating  = Column(Float)
    delay_history_score = Column(Float)

    tasks               = relationship("Task", back_populates="employee")
    performance_records = relationship("PerformanceHistory", back_populates="employee")
    project_memberships = relationship("ProjectMember", back_populates="employee")


# ----------------------
# Project Table
# ----------------------
class Project(Base):
    __tablename__ = "projects"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    description = Column(String, nullable=True)
    manager_id  = Column(Integer, ForeignKey("managers.id"))
    status      = Column(String, default="active")  # active / completed / on_hold

    manager = relationship("Manager", back_populates="projects")
    members = relationship("ProjectMember", back_populates="project")
    tasks   = relationship("Task", back_populates="project")


# ----------------------
# ProjectMember Table
# ----------------------
class ProjectMember(Base):
    __tablename__ = "project_members"

    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    employee_id = Column(Integer, ForeignKey("employees.id"))
    role        = Column(String, nullable=True)  # role in this project

    project  = relationship("Project", back_populates="members")
    employee = relationship("Employee", back_populates="project_memberships")


# ----------------------
# Task Table
# ----------------------
class Task(Base):
    __tablename__ = "tasks"

    id            = Column(Integer, primary_key=True, index=True)
    title         = Column(String, nullable=False)
    complexity    = Column(Float)
    deadline      = Column(Date)
    emergency_flag= Column(Boolean, default=False)
    status        = Column(String)   # active / pending / done
    project_id    = Column(Integer, ForeignKey("projects.id"), nullable=True)

    assigned_to   = Column(Integer, ForeignKey("employees.id"))
    employee      = relationship("Employee", back_populates="tasks")
    project       = relationship("Project", back_populates="tasks")


# ----------------------
# Performance History Table
# ----------------------
class PerformanceHistory(Base):
    __tablename__ = "performance_history"

    id               = Column(Integer, primary_key=True, index=True)
    employee_id      = Column(Integer, ForeignKey("employees.id"))
    date             = Column(Date)
    performance_score= Column(Float)
    tasks_completed  = Column(Integer)

    employee = relationship("Employee", back_populates="performance_records")


# ----------------------
# Alert Table
# ----------------------
class Alert(Base):
    __tablename__ = "alerts"

    id          = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer)
    message     = Column(String)
    risk_level  = Column(String)
    suggestion  = Column(String)


# ----------------------
# Reassign History Table
# ----------------------
class ReassignHistory(Base):
    __tablename__ = "reassign_history"

    id               = Column(Integer, primary_key=True, index=True)
    task_id          = Column(Integer)
    task_title       = Column(String)
    from_employee_id = Column(Integer)
    from_name        = Column(String)
    to_employee_id   = Column(Integer)
    to_name          = Column(String)
    reassigned_at    = Column(Date)
    note             = Column(String, nullable=True)