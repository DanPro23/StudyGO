import os
import json
import random
import models
from fastapi import FastAPI, Depends, Request, Form, WebSocket, WebSocketDisconnect, Query
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from database import engine, get_db
from datetime import datetime, timedelta

models.Base.metadata.create_all(bind=engine)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(BASE_DIR, 'db1.sqlite')}"

app = FastAPI()
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

MODULES_INFO = [
    ("1. M1 Знайомство з Python", [
        "Введення в мову Python", "Форматовані рядки та перетворення типів",
        "Робота з рядками", "Проєкт та бліц-презентація (Відкритий урок)"
    ]),
    ("2. M2 Керуючі конструкції", [
        "Логічний тип даних. Оператори порівняння", "Умовний оператор if-else",
        "Цикл while", "Цикл for", "Вкладені цикли (Відкритий урок)"
    ]),
    ("3. M3 Функції та модулі", [
        "Створення та виклик функцій", "Область видимості змінних",
        "Вбудовані модулі Python", "Створення власних модулів (Відкритий урок)"
    ]),
    ("4. M4 Модуль Turtle (черепашка)", [
        "Основи роботи з Turtle", "Малювання геометричних фігур", "Кольори та заливка",
        "Складні візерунки за допомогою циклів", "Управління з клавіатури", "Створення міні-гри (Відкритий урок)"
    ]),
    ("5. M5 Об'єктно-орієнтоване програмування", [
        "Класи та об'єкти", "Атрибути та методи класу", "Конструктор __init__",
        "Інкапсуляція та успадкування", "Поліморфізм. Практикум (Відкритий урок)"
    ]),
    ("6. M6 Створення ігор на Pygame", [
        "Основи Pygame. Створення вікна", "Малювання примітивів",
        "Обробка подій та рух", "Зіткнення та завершення гри", "Реліз проєкту"
    ])
]


def get_student_details(user, group, overrides, now):
    base_date = group.started_at if group.started_at else now
    rng = random.Random(user.id)

    if user.id % 5 == 0:
        sr = rng.randint(15, 35)
        wr = rng.randint(20, 40)
        dr = rng.randint(20, 40)
        lr = 100 - sr - wr - dr
        att_weights = [30, 60, 10]
    else:
        sr = rng.randint(40, 95)
        wr = rng.randint(5, 100 - sr) if sr < 95 else 5
        rem = 100 - sr - wr
        dr = rem // 2
        lr = rem - dr
        att_weights = [100 - rng.randint(0, 15) - rng.randint(0, 10), rng.randint(0, 15), rng.randint(0, 10)]

    student_weights = [sr, wr, dr, lr]

    student_modules = []
    student_attendance = []
    unchecked_hw_list = []

    total_lessons_counter = 0
    total_tasks_all = 0
    opened_tasks_all = 0
    completed_tasks_all = 0
    current_absence_streak = 0
    max_absence_streak = 0

    for m_idx, (m_name, lesson_titles) in enumerate(MODULES_INFO):
        mod = {"name": m_name, "lessons": [], "progress": 0}
        total_tasks_mod = 0
        completed_tasks_mod = 0

        for l_idx, l_title in enumerate(lesson_titles):
            lesson_date = base_date + timedelta(weeks=total_lessons_counter)
            is_open = lesson_date.date() <= now.date()

            tasks = []
            tasks_for_lesson = (total_lessons_counter % 2) + 1
            for t in range(tasks_for_lesson):
                total_tasks_mod += 1
                total_tasks_all += 1

                if is_open:
                    opened_tasks_all += 1
                    hw_id = f"{group.id}_{user.id}_{total_lessons_counter}_{t}"
                    if hw_id in overrides:
                        color = overrides[hw_id]
                    else:
                        color = rng.choices(["success", "warning", "danger", "light"], weights=student_weights)[0]

                    if color == "success":
                        completed_tasks_mod += 1
                        completed_tasks_all += 1

                    if color == "warning":
                        unchecked_hw_list.append({
                            "hw_id": hw_id,
                            "group_id": group.id,
                            "group_name": group.name,
                            "student_name": f"{user.first_name} {user.last_name}",
                            "task_name": f"М{m_idx + 1}У{l_idx + 1} {l_title.replace(' (Відкритий урок)', '')} (Завдання {t + 1})"
                        })
                else:
                    color = "secondary"
                tasks.append({"num": t + 1, "color": color})

            if is_open:
                att_color = rng.choices(["att-green", "att-red", "att-gray"], weights=att_weights)[0]
                if att_color == "att-red":
                    current_absence_streak += 1
                    if current_absence_streak > max_absence_streak:
                        max_absence_streak = current_absence_streak
                else:
                    current_absence_streak = 0
            else:
                att_color = "att-gray"

            if total_lessons_counter < 16:
                student_attendance.append({
                    "color": att_color,
                    "title": f"М{m_idx + 1}У{l_idx + 1} {l_title}",
                    "date_str": lesson_date.strftime('%d.%m.%Y %H:%M')
                })

            mod["lessons"].append({
                "global_id": total_lessons_counter + 1,
                "title": f"М{m_idx + 1}У{l_idx + 1} {l_title}",
                "status": "Відкритий" if is_open else "Заплановано",
                "tasks": tasks
            })
            total_lessons_counter += 1

        if total_tasks_mod > 0:
            mod["progress"] = int((completed_tasks_mod / total_tasks_mod) * 100)
        student_modules.append(mod)

    overall_progress = int((completed_tasks_all / opened_tasks_all) * 100) if opened_tasks_all > 0 else 0
    return overall_progress, max_absence_streak, student_modules, student_attendance, unchecked_hw_list


def get_global_platform_data(db: Session):
    groups = db.query(models.Group).all()
    now = datetime.now()
    overrides_db = db.query(models.HomeworkOverride).all()
    overrides = {o.hw_id: o.color for o in overrides_db}

    upcoming_special = []
    unchecked_hw = []

    for group in groups:
        base_date = group.started_at if group.started_at else now
        total_lessons = 0
        found_special = False

        for m_idx, (m_name, lesson_titles) in enumerate(MODULES_INFO):
            for l_idx, l_title in enumerate(lesson_titles):
                lesson_date = base_date + timedelta(weeks=total_lessons)
                is_special = ("Відкритий урок" in l_title or "Реліз" in l_title)

                if is_special and lesson_date > now and not found_special:
                    upcoming_special.append({
                        "group_id": group.id,
                        "group_name": group.name,
                        "title": f"М{m_idx + 1}У{l_idx + 1} {l_title}",
                        "date": lesson_date.strftime('%d.%m.%Y %H:%M'),
                        "timestamp": lesson_date
                    })
                    found_special = True
                total_lessons += 1

        students_data = db.query(models.User).join(models.GroupStudent).filter(
            models.GroupStudent.group_id == group.id).all()
        for user in students_data:
            _, _, _, _, un_hw = get_student_details(user, group, overrides, now)
            unchecked_hw.extend(un_hw)

    upcoming_special.sort(key=lambda x: x["timestamp"])
    return upcoming_special, unchecked_hw


@app.get("/")
def read_dashboard(request: Request, db: Session = Depends(get_db)):
    groups = db.query(models.Group).all()
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request, "groups": groups}
    )


@app.get("/admin/users")
def admin_users_page(request: Request, db: Session = Depends(get_db)):
    users = db.query(models.User).all()
    return templates.TemplateResponse(
        request=request,
        name="admin_users.html",
        context={"request": request, "users": users}
    )


@app.post("/admin/users/add")
def add_user(
        username: str = Form(...),
        first_name: str = Form(...),
        last_name: str = Form(...),
        role: str = Form(...),
        phone_number: str = Form(...),
        email: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db)
):
    new_user = models.User(
        username=username,
        first_name=first_name,
        last_name=last_name,
        role=role,
        phone_number=phone_number,
        email=email,
        password_hash=password
    )
    db.add(new_user)
    db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@app.get("/admin/groups")
def admin_groups_page(request: Request, db: Session = Depends(get_db)):
    groups = db.query(models.Group).all()
    teachers = db.query(models.User).filter(models.User.role == "Викладач").all()
    students = db.query(models.User).filter(models.User.role == "Студент").order_by(models.User.first_name,
                                                                                    models.User.last_name).all()
    tutors = db.query(models.User).filter(models.User.role == "Тьютор").all()
    managers = db.query(models.User).filter(models.User.role == "Менеджер").all()

    assignments = db.query(models.GroupStudent).all()
    group_students_map = {}
    for a in assignments:
        if a.group_id not in group_students_map:
            group_students_map[a.group_id] = []
        group_students_map[a.group_id].append(a.student_id)

    return templates.TemplateResponse(
        request=request,
        name="admin_groups.html",
        context={
            "request": request,
            "groups": groups,
            "teachers": teachers,
            "students": students,
            "tutors": tutors,
            "managers": managers,
            "group_students_map_json": json.dumps(group_students_map)
        }
    )


@app.post("/admin/groups/add")
def add_group(
        name: str = Form(...),
        course_name: str = Form(...),
        type: str = Form(...),
        status: str = Form(...),
        format: str = Form(...),
        language: str = Form(...),
        started_at: str = Form(...),
        teacher_id: int | None = Form(None),
        tutor_id: int | None = Form(None),
        manager_id: int | None = Form(None),
        db: Session = Depends(get_db)
):
    new_group = models.Group(
        name=name,
        course_name=course_name,
        type=type,
        status=status,
        format=format,
        language=language,
        started_at=datetime.strptime(started_at, "%Y-%m-%dT%H:%M"),
        teacher_id=teacher_id,
        tutor_id=tutor_id,
        manager_id=manager_id
    )
    db.add(new_group)
    db.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)


@app.get("/admin/groups/edit/{group_id}")
def edit_group_page(group_id: int, request: Request, db: Session = Depends(get_db)):
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    teachers = db.query(models.User).filter(models.User.role == "Викладач").all()
    tutors = db.query(models.User).filter(models.User.role == "Тьютор").all()
    managers = db.query(models.User).filter(models.User.role == "Менеджер").all()
    return templates.TemplateResponse(
        request=request,
        name="admin_group_edit.html",
        context={
            "request": request,
            "group": group,
            "teachers": teachers,
            "tutors": tutors,
            "managers": managers
        }
    )


@app.post("/admin/groups/edit/{group_id}")
def edit_group_post(
        group_id: int,
        name: str = Form(...),
        course_name: str = Form(...),
        type: str = Form(...),
        status: str = Form(...),
        format: str = Form(...),
        language: str = Form(...),
        started_at: str = Form(...),
        teacher_id: int | None = Form(None),
        tutor_id: int | None = Form(None),
        manager_id: int | None = Form(None),
        db: Session = Depends(get_db)
):
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if group:
        group.name = name
        group.course_name = course_name
        group.type = type
        group.status = status
        group.format = format
        group.language = language
        group.started_at = datetime.strptime(started_at, "%Y-%m-%dT%H:%M")
        group.teacher_id = teacher_id
        group.tutor_id = tutor_id
        group.manager_id = manager_id
        db.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)


@app.post("/admin/groups/add-student")
def add_student_to_group(
        group_id: int = Form(...),
        student_ids: list[int] = Form(...),
        student_status: str = Form(...),
        db: Session = Depends(get_db)
):
    for sid in student_ids:
        exists = db.query(models.GroupStudent).filter_by(group_id=group_id, student_id=sid).first()
        if not exists:
            new_assignment = models.GroupStudent(
                group_id=group_id,
                student_id=sid,
                student_status=student_status
            )
            db.add(new_assignment)

    db.commit()
    return RedirectResponse(url="/admin/groups", status_code=303)


@app.get("/group/{group_id}")
def group_detail_page(group_id: int, request: Request, db: Session = Depends(get_db)):
    group = db.query(models.Group).filter(models.Group.id == group_id).first()
    if not group:
        return RedirectResponse(url="/", status_code=303)

    students_data = db.query(models.User, models.GroupStudent.student_status).join(models.GroupStudent).filter(
        models.GroupStudent.group_id == group_id).all()
    overrides_db = db.query(models.HomeworkOverride).all()
    overrides = {o.hw_id: o.color for o in overrides_db}

    now = datetime.now()
    base_date = group.started_at if group.started_at else now
    ukr_weekdays = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "НД"]

    schedule_modules = []
    total_lessons_counter = 0
    for m_idx, (m_name, lesson_titles) in enumerate(MODULES_INFO):
        mod = {"name": m_name, "lessons": []}
        for l_idx, l_title in enumerate(lesson_titles):
            lesson_date = base_date + timedelta(weeks=total_lessons_counter)
            is_open = lesson_date.date() <= now.date()
            mod["lessons"].append({
                "global_id": total_lessons_counter + 1,
                "title": f"М{m_idx + 1}У{l_idx + 1} {l_title}",
                "date_str": lesson_date.strftime('%d.%m.%Y %H:%M'),
                "weekday": ukr_weekdays[lesson_date.weekday()],
                "status": "Відкритий" if is_open else "Заплановано"
            })
            total_lessons_counter += 1
        schedule_modules.append(mod)

    students_detailed = []
    for user, status in students_data:
        overall_progress, _, student_modules, student_attendance, _ = get_student_details(user, group, overrides, now)
        students_detailed.append({
            "user": user,
            "status": status,
            "modules": student_modules,
            "attendance": student_attendance,
            "overall_progress": overall_progress
        })

    return templates.TemplateResponse(
        request=request, name="group_detail.html",
        context={"request": request, "group": group, "schedule_modules": schedule_modules,
                 "students_detailed": students_detailed}
    )


@app.get("/admin/users/edit/{user_id}")
def edit_user_page(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    return templates.TemplateResponse(
        request=request,
        name="admin_user_edit.html",
        context={"request": request, "user": user}
    )


@app.post("/admin/users/edit/{user_id}")
def edit_user_post(
        user_id: int,
        username: str = Form(...),
        first_name: str = Form(...),
        last_name: str = Form(...),
        role: str = Form(...),
        phone_number: str = Form(...),
        email: str = Form(...),
        db: Session = Depends(get_db)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user:
        user.username = username
        user.first_name = first_name
        user.last_name = last_name
        user.role = role
        user.phone_number = phone_number
        user.email = email
        db.commit()
    return RedirectResponse(url="/admin/users", status_code=303)


@app.get("/lessons/upcoming")
def upcoming_lessons_page(request: Request, db: Session = Depends(get_db)):
    upcoming_special, _ = get_global_platform_data(db)
    return templates.TemplateResponse(
        request=request, name="upcoming_lessons.html",
        context={"request": request, "lessons": upcoming_special}
    )


@app.get("/homework/unchecked")
def unchecked_hw_page(request: Request, db: Session = Depends(get_db)):
    groups = db.query(models.Group).all()
    _, unchecked_hw = get_global_platform_data(db)
    return templates.TemplateResponse(
        request=request, name="unchecked_hw.html",
        context={"request": request, "homeworks": unchecked_hw, "groups": groups}
    )


@app.post("/api/homework/status")
async def change_hw_status(request: Request, db: Session = Depends(get_db)):
    data = await request.form()
    hw_id = data.get("hw_id")
    color = data.get("color")

    override = db.query(models.HomeworkOverride).filter_by(hw_id=hw_id).first()
    if override:
        override.color = color
    else:
        override = models.HomeworkOverride(hw_id=hw_id, color=color)
        db.add(override)
    db.commit()
    return {"status": "ok"}


@app.websocket("/ws/bot")
async def bot_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    await websocket.accept()
    try:
        upcoming, unchecked = get_global_platform_data(db)
        await websocket.send_json({
            "type": "update",
            "counts": {"upcoming": len(upcoming), "unchecked": len(unchecked)}
        })
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass


@app.get("/monitoring")
def monitoring_page(request: Request, db: Session = Depends(get_db)):
    now = datetime.now()
    overrides_db = db.query(models.HomeworkOverride).all()
    overrides = {o.hw_id: o.color for o in overrides_db}

    low_progress = []
    high_absences = []

    groups = db.query(models.Group).all()
    for group in groups:
        students = db.query(models.User).join(models.GroupStudent).filter(
            models.GroupStudent.group_id == group.id).all()
        for user in students:
            overall_progress, absences_count, _, _, _ = get_student_details(user, group, overrides, now)

            if overall_progress < 40:
                low_progress.append({
                    "student": f"{user.first_name} {user.last_name}",
                    "group": group.name,
                    "progress": overall_progress,
                    "absences": absences_count
                })

            if absences_count >= 2:
                high_absences.append({
                    "student": f"{user.first_name} {user.last_name}",
                    "group": group.name,
                    "progress": overall_progress,
                    "absences": absences_count
                })

    return templates.TemplateResponse(
        request=request, name="monitoring.html",
        context={"request": request, "low_progress": low_progress, "high_absences": high_absences}
    )


@app.get("/api/search")
def api_search(q: str = Query(""), db: Session = Depends(get_db)):
    if not q:
        return []
    users = db.query(models.User).filter(
        models.User.role == "Студент",
        (models.User.first_name.ilike(f"%{q}%")) | (models.User.last_name.ilike(f"%{q}%"))
    ).limit(10).all()
    return [{"id": u.id, "name": f"{u.first_name} {u.last_name}"} for u in users]


@app.get("/api/student/{student_id}")
def api_student_info(student_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == student_id).first()
    if not user:
        return {}

    group_students = db.query(models.GroupStudent).filter(models.GroupStudent.student_id == user.id).all()
    group_names = []
    progs = []
    now = datetime.now()
    overrides_db = db.query(models.HomeworkOverride).all()
    overrides = {o.hw_id: o.color for o in overrides_db}

    for gs in group_students:
        group = db.query(models.Group).filter(models.Group.id == gs.group_id).first()
        if group:
            group_names.append(group.name)
            prog, _, _, _, _ = get_student_details(user, group, overrides, now)
            progs.append(prog)

    avg_prog = sum(progs) // len(progs) if progs else 0

    return {
        "first_name": user.first_name,
        "last_name": user.last_name,
        "username": user.username,
        "password": user.password_hash,
        "groups": ", ".join(group_names) if group_names else "Немає",
        "progress": avg_prog
    }
