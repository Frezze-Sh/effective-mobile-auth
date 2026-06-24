import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "effective_mobile_tz",
    "user": "postgres",
    "password": "ВАШ_ПАРОЛЬ!!!"  # Если пароль есть, укажи здесь
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)