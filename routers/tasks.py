from fastapi import APIRouter, HTTPException, status, Depends
from models import TaskCreate, TaskResponse
from auth import get_current_user
from permissions import check_permission
from database import get_connection
from psycopg2.extras import RealDictCursor
from typing import List, Optional

router = APIRouter(prefix="/tasks", tags=["Бизнес-объекты"])


@router.get("/", response_model=List[TaskResponse])
def get_tasks(
        category_id: Optional[int] = None,
        current_user: dict = Depends(get_current_user)
):
    """Получить задачи с учётом прав доступа"""
    # Проверка права на чтение
    check_permission(current_user, "tasks", "read")

    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Проверяем право на чтение всех задач
    try:
        check_permission(current_user, "tasks", "read_all")
        can_read_all = True
    except HTTPException:
        can_read_all = False

    if can_read_all:
        # Админ и менеджер видят все задачи
        if category_id:
            cur.execute("""
                SELECT * FROM tasks WHERE category_id = %s
                ORDER BY created_at DESC
            """, (category_id,))
        else:
            cur.execute("SELECT * FROM tasks ORDER BY created_at DESC")
    else:
        # Обычный пользователь видит только свои задачи
        if category_id:
            cur.execute("""
                SELECT * FROM tasks 
                WHERE owner_id = %s AND category_id = %s
                ORDER BY created_at DESC
            """, (current_user["id"], category_id))
        else:
            cur.execute("""
                SELECT * FROM tasks 
                WHERE owner_id = %s
                ORDER BY created_at DESC
            """, (current_user["id"],))

    tasks = cur.fetchall()
    cur.close()
    conn.close()

    return [dict(t) for t in tasks]


@router.post("/", response_model=TaskResponse)
def create_task(
        task: TaskCreate,
        current_user: dict = Depends(get_current_user)
):
    """Создать новую задачу"""
    # Проверка права на создание
    check_permission(current_user, "tasks", "create")

    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        INSERT INTO tasks (title, description, priority, category_id, owner_id)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, title, description, owner_id, category_id, priority, is_done, created_at, updated_at
    """, (task.title, task.description, task.priority, task.category_id, current_user["id"]))

    new_task = cur.fetchone()
    conn.commit()

    cur.close()
    conn.close()

    return dict(new_task)


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
        task_id: int,
        task: TaskCreate,
        current_user: dict = Depends(get_current_user)
):
    """Обновить задачу"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Проверяем существование задачи
    cur.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))
    existing_task = cur.fetchone()

    if not existing_task:
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена"
        )

    # Проверяем, является ли пользователь владельцем
    is_owner = existing_task["owner_id"] == current_user["id"]

    if is_owner:
        # Проверка права на обновление своих задач
        check_permission(current_user, "tasks", "update", is_owner=True)
    else:
        # Проверка права на обновление чужих задач
        check_permission(current_user, "tasks", "update_all")

    cur.execute("""
        UPDATE tasks 
        SET title = %s, description = %s, priority = %s, 
            category_id = %s, updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
        RETURNING id, title, description, owner_id, category_id, priority, is_done, created_at, updated_at
    """, (task.title, task.description, task.priority, task.category_id, task_id))

    updated_task = cur.fetchone()
    conn.commit()

    cur.close()
    conn.close()

    return dict(updated_task)


@router.delete("/{task_id}")
def delete_task(
        task_id: int,
        current_user: dict = Depends(get_current_user)
):
    """Удалить задачу"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Проверяем существование задачи
    cur.execute("SELECT * FROM tasks WHERE id = %s", (task_id,))
    existing_task = cur.fetchone()

    if not existing_task:
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена"
        )

    # Проверяем, является ли пользователь владельцем
    is_owner = existing_task["owner_id"] == current_user["id"]

    if is_owner:
        # Проверка права на удаление своих задач
        check_permission(current_user, "tasks", "delete", is_owner=True)
    else:
        # Проверка права на удаление чужих задач
        check_permission(current_user, "tasks", "delete_all")

    cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    conn.commit()

    cur.close()
    conn.close()

    return {"message": f"Задача {task_id} удалена"}