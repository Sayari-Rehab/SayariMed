"""
core/database.py
----------------
Conexión única a la base de datos de Sayari Med.

Este es el ÚNICO archivo que sabe cómo conectarse a la base de datos.
Todos los demás le piden a él.

Si mañana migramos de SQLite a Postgres, SOLO se cambia este archivo.
"""

import os
import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from contextlib import contextmanager

from config.settings import DATABASE_URL

# ============================================================
# LÓGICA DE CONEXIÓN (TURSO O LOCAL)
# ============================================================
try:
    # 1. Intentar leer de los Secrets de Streamlit (Nube)
    TURSO_URL = st.secrets.get("TURSO_URL", None)
    TURSO_TOKEN = st.secrets.get("TURSO_TOKEN", None)
except Exception:
    # 2. Si estamos en la PC, leer del archivo .env
    TURSO_URL = os.getenv("TURSO_URL")
    TURSO_TOKEN = os.getenv("TURSO_TOKEN")

if TURSO_URL and TURSO_TOKEN:
    # Conectar a la nube (Turso)
    url_limpia = TURSO_URL.replace("libsql://", "")
    DATABASE_URL_FINAL = f"sqlite+libsql://{url_limpia}/?authToken={TURSO_TOKEN}&secure=true"
    print("🔗 Conectado a Turso (Nube)")
else:
    # Conectar a la base de datos local de tu PC
    DATABASE_URL_FINAL = DATABASE_URL
    print("💻 Conectado a SQLite (Local)")


# ============================================================
# MOTOR DE LA BASE DE DATOS
# ============================================================
engine = create_engine(
    DATABASE_URL_FINAL,
    echo=False,
    future=True,
    connect_args={"check_same_thread": False} if "sqlite:///" in DATABASE_URL_FINAL else {},
)


# ============================================================
# SESIONES
# ============================================================
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


# ============================================================
# BASE DE LOS MODELOS
# ============================================================
Base = declarative_base()


# ============================================================
# FUNCIONES DE USO
# ============================================================
def get_db():
    """Generador de sesiones. Se usa en FastAPI y scripts."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_session():
    """Context manager para usar en scripts y Streamlit."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def crear_tablas():
    """
    Crea todas las tablas en la base de datos.
    Se llama UNA vez al inicio (o cuando se agrega un modelo nuevo).
    """
    # Importamos TODOS los modelos para que SQLAlchemy los registre.
    # Al importar el paquete 'modelos', su __init__.py carga todas las tablas.
    import modelos  # noqa: F401
    
    Base.metadata.create_all(bind=engine)


def drop_tablas():
    """
    ⚠️ PELIGROSO: borra TODAS las tablas y sus datos.
    Solo se usa en desarrollo o para pruebas.
    """
    import modelos  # noqa: F401

    Base.metadata.drop_all(bind=engine)