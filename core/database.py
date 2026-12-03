"""
core/database.py
----------------
Conexión única a la base de datos de Sayari Med.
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
    # Conectar a la nube (Turso) usando el método oficial
    # Se limpia el "libsql://" para que el dialecto de SQLAlchemy lo maneje
    url_limpia = TURSO_URL.replace("libsql://", "")
    DATABASE_URL_FINAL = f"sqlite+libsql://{url_limpia}"
    CONNECT_ARGS = {"auth_token": TURSO_TOKEN, "secure": True}
    print("🔗 Conectado a Turso (Nube)")
else:
    # Conectar a la base de datos local de tu PC
    DATABASE_URL_FINAL = DATABASE_URL
    CONNECT_ARGS = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
    print("💻 Conectado a SQLite (Local)")


# ============================================================
# MOTOR DE LA BASE DE DATOS
# ============================================================
engine = create_engine(
    DATABASE_URL_FINAL,
    echo=False,
    future=True,
    connect_args=CONNECT_ARGS,
)


# ============================================================
# SESIONES Y BASE
# ============================================================
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)

Base = declarative_base()


# ============================================================
# FUNCIONES DE USO
# ============================================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_session():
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
    import modelos  # noqa: F401
    Base.metadata.create_all(bind=engine)


def drop_tablas():
    import modelos  # noqa: F401
    Base.metadata.drop_all(bind=engine)
