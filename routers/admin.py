from fastapi import APIRouter, HTTPException, status, Depends
from models import AccessRuleCreate, AccessRuleResponse
from auth import get_current_user
from permissions import check_permission
from database import get_connection
from psycopg2.extras import RealDictCursor
from typing import List

router = APIRouter(prefix="/admin", tags=["Администрирование"])


def require_admin(current_user: dict = Depends(get_current_user)):
    """Проверка, что пользователь является администратором"""
    if current_user["role_id"] != 1:  # role_id=1 это admin
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён: требуются права администратора"
        )
    return current_user


@router.get("/rules", response_model=List[AccessRuleResponse])
def get_all_rules(admin: dict = Depends(require_admin)):
    """Получить все правила доступа"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT ar.*, r.name as role_name, e.name as element_name
        FROM access_rules ar
        JOIN roles r ON ar.role_id = r.id
        JOIN business_elements e ON ar.element_id = e.id
        ORDER BY r.name, e.name
    """)

    rules = cur.fetchall()
    cur.close()
    conn.close()

    return [dict(r) for r in rules]


@router.post("/rules", response_model=AccessRuleResponse)
def create_rule(
        rule: AccessRuleCreate,
        admin: dict = Depends(require_admin)
):
    """Создать новое правило доступа"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Проверка существования роли и элемента
    cur.execute("SELECT id FROM roles WHERE id = %s", (rule.role_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Роль не найдена"
        )

    cur.execute("SELECT id FROM business_elements WHERE id = %s", (rule.element_id,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Бизнес-элемент не найден"
        )

    cur.execute("""
        INSERT INTO access_rules 
        (role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (role_id, element_id) DO UPDATE SET
            can_read = EXCLUDED.can_read,
            can_read_all = EXCLUDED.can_read_all,
            can_create = EXCLUDED.can_create,
            can_update = EXCLUDED.can_update,
            can_update_all = EXCLUDED.can_update_all,
            can_delete = EXCLUDED.can_delete,
            can_delete_all = EXCLUDED.can_delete_all
        RETURNING id, role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all
    """, (
        rule.role_id, rule.element_id,
        rule.can_read, rule.can_read_all,
        rule.can_create, rule.can_update, rule.can_update_all,
        rule.can_delete, rule.can_delete_all
    ))

    new_rule = cur.fetchone()
    conn.commit()

    cur.close()
    conn.close()

    return dict(new_rule)


@router.put("/rules/{rule_id}", response_model=AccessRuleResponse)
def update_rule(
        rule_id: int,
        rule: AccessRuleCreate,
        admin: dict = Depends(require_admin)
):
    """Обновить правило доступа"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        UPDATE access_rules 
        SET can_read = %s, can_read_all = %s, can_create = %s, 
            can_update = %s, can_update_all = %s, can_delete = %s, can_delete_all = %s
        WHERE id = %s
        RETURNING id, role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all
    """, (
        rule.can_read, rule.can_read_all,
        rule.can_create, rule.can_update, rule.can_update_all,
        rule.can_delete, rule.can_delete_all,
        rule_id
    ))

    updated_rule = cur.fetchone()

    if not updated_rule:
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Правило не найдено"
        )

    conn.commit()
    cur.close()
    conn.close()

    return dict(updated_rule)


@router.get("/roles")
def get_all_roles(admin: dict = Depends(require_admin)):
    """Получить все роли"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("SELECT * FROM roles ORDER BY id")
    roles = cur.fetchall()

    cur.close()
    conn.close()

    return [dict(r) for r in roles]


@router.get("/elements")
def get_all_elements(admin: dict = Depends(require_admin)):
    """Получить все бизнес-элементы"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("SELECT * FROM business_elements ORDER BY id")
    elements = cur.fetchall()

    cur.close()
    conn.close()

    return [dict(e) for e in elements]