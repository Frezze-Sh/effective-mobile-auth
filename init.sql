-- Таблица ролей
CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT
);

-- Таблица бизнес-объектов (ресурсов)
CREATE TABLE IF NOT EXISTS business_elements (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT
);

-- Таблица правил доступа
CREATE TABLE IF NOT EXISTS access_rules (
    id SERIAL PRIMARY KEY,
    role_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    element_id INTEGER REFERENCES business_elements(id) ON DELETE CASCADE,
    can_read BOOLEAN DEFAULT FALSE,
    can_read_all BOOLEAN DEFAULT FALSE,
    can_create BOOLEAN DEFAULT FALSE,
    can_update BOOLEAN DEFAULT FALSE,
    can_update_all BOOLEAN DEFAULT FALSE,
    can_delete BOOLEAN DEFAULT FALSE,
    can_delete_all BOOLEAN DEFAULT FALSE,
    UNIQUE(role_id, element_id)
);

-- Таблица пользователей
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100),
    middle_name VARCHAR(100),
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password TEXT NOT NULL,
    role_id INTEGER REFERENCES roles(id) DEFAULT 3,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица сессий (для logout)
CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    token TEXT UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица задач (бизнес-объекты)
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    owner_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER,
    priority INTEGER DEFAULT 2,
    is_done BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индексы
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token);
CREATE INDEX IF NOT EXISTS idx_access_rules_role ON access_rules(role_id);
CREATE INDEX IF NOT EXISTS idx_tasks_owner ON tasks(owner_id);
CREATE INDEX IF NOT EXISTS idx_tasks_category ON tasks(category_id);
CREATE INDEX IF NOT EXISTS idx_tasks_is_done ON tasks(is_done);

-- Начальные данные: роли
INSERT INTO roles (name, description) VALUES
    ('admin', 'Администратор системы'),
    ('manager', 'Менеджер'),
    ('user', 'Обычный пользователь'),
    ('guest', 'Гость')
ON CONFLICT (name) DO NOTHING;

-- Начальные данные: бизнес-объекты
INSERT INTO business_elements (name, description) VALUES
    ('tasks', 'Задачи'),
    ('users', 'Пользователи'),
    ('categories', 'Категории'),
    ('access_rules', 'Правила доступа')
ON CONFLICT (name) DO NOTHING;

-- Начальные данные: правила доступа
-- Admin: полный доступ ко всему
INSERT INTO access_rules (role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all)
SELECT r.id, e.id, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE
FROM roles r, business_elements e
WHERE r.name = 'admin'
ON CONFLICT (role_id, element_id) DO NOTHING;

-- Manager: может читать все задачи, создавать, обновлять свои, удалять свои
INSERT INTO access_rules (role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all)
SELECT r.id, e.id, TRUE, TRUE, TRUE, TRUE, FALSE, TRUE, FALSE
FROM roles r, business_elements e
WHERE r.name = 'manager' AND e.name = 'tasks'
ON CONFLICT (role_id, element_id) DO NOTHING;

-- User: может читать свои задачи, создавать, обновлять свои, удалять свои
INSERT INTO access_rules (role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all)
SELECT r.id, e.id, TRUE, FALSE, TRUE, TRUE, FALSE, TRUE, FALSE
FROM roles r, business_elements e
WHERE r.name = 'user' AND e.name = 'tasks'
ON CONFLICT (role_id, element_id) DO NOTHING;

-- Guest: только чтение своих задач
INSERT INTO access_rules (role_id, element_id, can_read, can_read_all, can_create, can_update, can_update_all, can_delete, can_delete_all)
SELECT r.id, e.id, TRUE, FALSE, FALSE, FALSE, FALSE, FALSE, FALSE
FROM roles r, business_elements e
WHERE r.name = 'guest' AND e.name = 'tasks'
ON CONFLICT (role_id, element_id) DO NOTHING;

-- Создаём тестового админа (пароль: admin123)
-- Хеш пароля нужно будет создать через Python, но для начала создадим пользователя
INSERT INTO users (first_name, last_name, email, hashed_password, role_id, is_active)
VALUES ('Админ', 'Системы', 'admin@test.com', '$2b$12$LJ3m4ys3Lk0KJ8K8K8K8K8K8K8K8K8K8K8K8K8K8K8K8K8K8K8K8', 1, TRUE)
ON CONFLICT (email) DO NOTHING;