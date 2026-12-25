# -*- coding: utf-8 -*-
"""
Настройки приложения барбершопа «Джентльмен».

Секреты и параметры берутся из .env (или переменных среды); образец —
.env.example. В коде секретов нет.
"""
import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-me")


def _resolve_db_path():
    """Полный путь к .mdb: драйвер Access не принимает относительный путь,
    поэтому расширяем DB_PATH от каталога проекта.
    """
    raw = os.environ.get("DB_PATH", "Барбершоп.mdb")
    return raw if os.path.isabs(raw) else os.path.join(BASE_DIR, raw)


DB_PATH = _resolve_db_path()
