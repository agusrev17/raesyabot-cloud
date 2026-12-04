from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_columns():
    """Tambah kolom baru ke tabel lama (SQLite create_all tidak mengubah tabel yang sudah ada)."""
    from sqlalchemy import text
    wanted = {"desired_running": "INTEGER DEFAULT 0", "deps_installed": "INTEGER DEFAULT 0", "last_error": "VARCHAR(600)"}
    with engine.begin() as c:
        cols = {r[1] for r in c.execute(text("PRAGMA table_info(bots)"))}
        for name, ddl in wanted.items():
            if cols and name not in cols:
                c.execute(text(f"ALTER TABLE bots ADD COLUMN {name} {ddl}"))
