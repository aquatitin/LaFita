from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "preguntes.db"

engine = create_engine(
    f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False}
)


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SQLModel.metadata.create_all(engine)
    _migra()


def _migra() -> None:
    """Migracions lleugeres per a bases de dades creades amb versions anteriors."""
    from sqlalchemy import text

    with engine.connect() as connexio:
        columnes = {fila[1] for fila in
                    connexio.execute(text("PRAGMA table_info(preguntes)"))}
        if "origen" not in columnes:
            connexio.execute(text(
                "ALTER TABLE preguntes ADD COLUMN origen TEXT NOT NULL DEFAULT 'propi'"
            ))
            connexio.commit()


def get_session():
    with Session(engine) as session:
        yield session
