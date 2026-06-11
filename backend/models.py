from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Integer
from sqlmodel import Field, SQLModel


class Pregunta(SQLModel, table=True):
    __tablename__ = "preguntes"

    id: str = Field(primary_key=True)
    part: str = Field(index=True)
    tema: Optional[int] = Field(default=None, index=True)
    # "any" és paraula reservada de Python; la columna SQL es diu "any" igualment
    any_examen: Optional[int] = Field(
        default=None, sa_column=Column("any", Integer, nullable=True)
    )
    enunciat: str
    opcio_a: str
    opcio_b: str
    opcio_c: str
    opcio_d: str
    correcta: str
    explicacio: str
    dificultat: str = Field(default="normal")
    origen: str = Field(default="propi")  # "propi" o "academia"
    font: str = Field(default="")
    referencia_legal: Optional[str] = Field(default=None)
    revisada: bool = Field(default=False)
    activa: bool = Field(default=True)
    creada_el: datetime = Field(default_factory=datetime.now)
    modificada_el: datetime = Field(default_factory=datetime.now)


class Objectiu(SQLModel, table=True):
    __tablename__ = "objectius"

    part: str = Field(primary_key=True)
    tema: int = Field(primary_key=True)
    objectiu: int = Field(default=0)


def pregunta_a_dict(p: Pregunta) -> dict:
    """Serialitza una pregunta per a l'API (exposa 'any' en lloc d'any_examen)."""
    return {
        "id": p.id,
        "part": p.part,
        "tema": p.tema,
        "any": p.any_examen,
        "enunciat": p.enunciat,
        "opcio_a": p.opcio_a,
        "opcio_b": p.opcio_b,
        "opcio_c": p.opcio_c,
        "opcio_d": p.opcio_d,
        "correcta": p.correcta,
        "explicacio": p.explicacio,
        "dificultat": p.dificultat,
        "origen": p.origen,
        "font": p.font,
        "referencia_legal": p.referencia_legal,
        "revisada": p.revisada,
        "activa": p.activa,
        "creada_el": p.creada_el.isoformat() if p.creada_el else None,
        "modificada_el": p.modificada_el.isoformat() if p.modificada_el else None,
    }
