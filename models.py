from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    phone_number = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, autoincrement=True)
    id_1c = Column(String)
    id_lms = Column(String)
    name = Column(String, unique=True, nullable=False)
    course_name = Column(String, nullable=False)
    type = Column(String, nullable=False)
    status = Column(String, nullable=False)
    format = Column(String, nullable=False)
    language = Column(String, nullable=False)
    location = Column(String)
    started_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    teacher_id = Column(Integer, ForeignKey("users.id"))
    tutor_id = Column(Integer, ForeignKey("users.id"))
    manager_id = Column(Integer, ForeignKey("users.id"))

    teacher = relationship("User", foreign_keys=[teacher_id])
    tutor = relationship("User", foreign_keys=[tutor_id])
    manager = relationship("User", foreign_keys=[manager_id])

class GroupStudent(Base):
    __tablename__ = "group_students"

    group_id = Column(Integer, ForeignKey("groups.id"), primary_key=True)
    student_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    student_status = Column(String, nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow)

class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_id = Column(Integer, ForeignKey("groups.id"), nullable=False)
    topic = Column(String, nullable=False)
    lesson_type = Column(String, nullable=False)
    scheduled_time = Column(DateTime, nullable=False)

class Homework(Base):
    __tablename__ = "homeworks"
    id = Column(Integer, primary_key=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"))
    student_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String, default="На перевірці")
    file_path = Column(String)

class HomeworkOverride(Base):
    __tablename__ = "homework_overrides"
    hw_id = Column(String, primary_key=True)
    color = Column(String, nullable=False)