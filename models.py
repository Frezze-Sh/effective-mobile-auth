from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

# Аутентификация
class UserRegister(BaseModel):
    first_name: str
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    email: EmailStr
    password: str
    password_confirm: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    email: Optional[EmailStr] = None

class UserResponse(BaseModel):
    id: int
    first_name: str
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    email: str
    role_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Бизнес-объекты (задачи)
class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority: int = 2
    category_id: Optional[int] = None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    owner_id: int
    category_id: Optional[int] = None
    priority: int
    is_done: bool
    created_at: datetime
    updated_at: datetime

# Администрирование
class AccessRuleCreate(BaseModel):
    role_id: int
    element_id: int
    can_read: bool = False
    can_read_all: bool = False
    can_create: bool = False
    can_update: bool = False
    can_update_all: bool = False
    can_delete: bool = False
    can_delete_all: bool = False

class AccessRuleResponse(BaseModel):
    id: int
    role_id: int
    element_id: int
    can_read: bool
    can_read_all: bool
    can_create: bool
    can_update: bool
    can_update_all: bool
    can_delete: bool
    can_delete_all: bool