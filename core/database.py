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
    TURSO_URL = st.secrets.get("TURSO_URL", None)
    TURSO_TOKEN = st.secrets.get("TURSO_TOKEN", None)
except Exception:
    TURSO_URL = os.getenv("TURSO_URL")
    TURSO_TOKEN = os.getenv("TURSO_TOKEN")

if TURSO_URL and TURSO_TOKEN:
    # Conexión a Turso usando el dialecto de pyturso
    url_limpia = TURSO_URL.replace("libsql://", "")
    # pyturso usa el esquema sqlite+turso_sync:// para conexiones remotas con sync
    # y requiere un archivo local como puente (se crea automáticamente si no existe)
    DATABASE_URL_FINAL = "sqlite+turso_sync:///local_sync.db"
    CONNECT_ARGS = {
        "remote_url": f"https://{url_limpia}",
        "auth_token": TURSO_TOKEN,
    }
    print("🔗 Conectado a Turso (Nube) con pyturso")
else:
    # Conexión local
    DATABASE_URL_FINAL = DATABASE_URL
    CONNECT_ARGS = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
    print("💻 Conectado a SQLite (Local)")

# ============================================================
# MOTOR Y SESIONES
# ============================================================
engine = create_engine(
    DATABASE_URL_FINAL,
    echo=False,
    future=True,
    connect_args=CONNECT_ARGS,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)

Base = declarative_base()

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
