from fastapi import HTTPException, status, Depends
from database import get_connection
from psycopg2.extras import RealDictCursor


def check_permission(
        current_user: dict,
        element_name: str,
        action: str,
        is_owner: bool = False
):
    """
    Проверяет права доступа пользователя к ресурсу.

    Args:
        current_user: данные текущего пользователя
        element_name: название бизнес-объекта (tasks, users, categories)
        action: действие (read, create, update, delete)
        is_owner: является ли пользователь владельцем объекта
    """
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT ar.*
        FROM access_rules ar
        JOIN roles r ON ar.role_id = r.id
        JOIN business_elements e ON ar.element_id = e.id
        WHERE r.id = %s AND e.name = %s
    """, (current_user["role_id"], element_name))

    rule = cur.fetchone()
    cur.close()
    conn.close()

    if not rule:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён: правило не найдено"
        )

    # Маппинг действий на поля
    action_map = {
        "read": "can_read",
        "read_all": "can_read_all",
        "create": "can_create",
        "update": "can_update",
        "update_all": "can_update_all",
        "delete": "can_delete",
        "delete_all": "can_delete_all"
    }

    field = action_map.get(action)
    if not field:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Неизвестное действие"
        )

    # Если действие требует прав на "все" объекты (не свои)
    if action.endswith("_all") and is_owner:
        # Если пользователь является владельцем, проверяем обычное право
        field = field.replace("_all", "")

    if not rule.get(field, False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Доступ запрещён: нет права {action}"
        )

    return True