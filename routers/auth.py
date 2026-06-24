from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm
from models import UserRegister, UserResponse, Token, UserUpdate
from auth import hash_password, verify_password, create_access_token, get_current_user, check_session_valid
from database import get_connection
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
from fastapi import Request

router = APIRouter(prefix="/auth", tags=["Аутентификация"])


@router.post("/register", response_model=UserResponse)
def register(user: UserRegister):
    # Проверка совпадения паролей
    if user.password != user.password_confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пароли не совпадают"
        )

    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Проверка существующего email
    cur.execute("SELECT id FROM users WHERE email = %s", (user.email,))
    if cur.fetchone():
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует"
        )

    # Хеширование пароля
    hashed_password = hash_password(user.password)

    # Создание пользователя (роль по умолчанию - user, id=3)
    cur.execute("""
        INSERT INTO users (first_name, last_name, middle_name, email, hashed_password, role_id)
        VALUES (%s, %s, %s, %s, %s, 3)
        RETURNING id, first_name, last_name, middle_name, email, role_id, is_active, created_at, updated_at
    """, (user.first_name, user.last_name, user.middle_name, user.email, hashed_password))

    new_user = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    return dict(new_user)


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT id, hashed_password, is_active 
        FROM users WHERE email = %s
    """, (form_data.username,))
    db_user = cur.fetchone()

    if not db_user or not db_user["is_active"]:
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль"
        )

    if not verify_password(form_data.password, db_user["hashed_password"]):
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль"
        )

    access_token = create_access_token(data={"sub": str(db_user["id"])})

    expire_time = datetime.utcnow() + timedelta(minutes=30)
    cur.execute("""
        INSERT INTO sessions (user_id, token, expires_at)
        VALUES (%s, %s, %s)
    """, (db_user["id"], access_token, expire_time))
    conn.commit()

    cur.close()
    conn.close()

    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/logout")
def logout(request: Request,current_user: dict = Depends(get_current_user)):
    """Инвалидация токена (выход из системы)"""
    # Извлекаем токен из заголовка
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Токен не найден"
        )

    token = auth_header.split(" ")[1]

    conn = get_connection()
    cur = conn.cursor()

    # Удаляем сессию из БД
    cur.execute("DELETE FROM sessions WHERE token = %s", (token,))
    conn.commit()

    cur.close()
    conn.close()

    return {"message": "Выход выполнен успешно"}


@router.get("/me", response_model=UserResponse)
def get_profile(current_user: dict = Depends(get_current_user)):
    """Получить текущий профиль"""
    return current_user


@router.put("/me", response_model=UserResponse)
def update_profile(
        user_update: UserUpdate,
        current_user: dict = Depends(get_current_user)
):
    """Обновить профиль текущего пользователя"""
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Собираем поля для обновления
    update_fields = []
    update_values = []

    if user_update.first_name is not None:
        update_fields.append("first_name = %s")
        update_values.append(user_update.first_name)

    if user_update.last_name is not None:
        update_fields.append("last_name = %s")
        update_values.append(user_update.last_name)

    if user_update.middle_name is not None:
        update_fields.append("middle_name = %s")
        update_values.append(user_update.middle_name)

    if user_update.email is not None:
        # Проверка уникальности email
        cur.execute("SELECT id FROM users WHERE email = %s AND id != %s",
                    (user_update.email, current_user["id"]))
        if cur.fetchone():
            cur.close()
            conn.close()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email уже используется другим пользователем"
            )
        update_fields.append("email = %s")
        update_values.append(user_update.email)

    if not update_fields:
        cur.close()
        conn.close()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нет данных для обновления"
        )

    update_fields.append("updated_at = CURRENT_TIMESTAMP")
    update_values.append(current_user["id"])

    query = f"""
        UPDATE users 
        SET {', '.join(update_fields)}
        WHERE id = %s
        RETURNING id, first_name, last_name, middle_name, email, role_id, is_active, created_at, updated_at
    """

    cur.execute(query, update_values)
    updated_user = cur.fetchone()
    conn.commit()

    cur.close()
    conn.close()

    return dict(updated_user)


@router.delete("/me")
def soft_delete_user(current_user: dict = Depends(get_current_user)):
    """Мягкое удаление пользователя (is_active = False)"""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE users 
        SET is_active = FALSE, updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
    """, (current_user["id"],))
    conn.commit()

    # Удаляем все сессии пользователя
    cur.execute("DELETE FROM sessions WHERE user_id = %s", (current_user["id"],))
    conn.commit()

    cur.close()
    conn.close()

    return {"message": "Аккаунт удалён"}