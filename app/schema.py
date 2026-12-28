"""Mise à jour d'une base créée par une version précédente de l'outil."""
from sqlalchemy import inspect, text

from app import db


def upgrade_schema():
    """Crée les tables manquantes, puis ajoute les colonnes manquantes aux anciennes tables."""
    db.create_all()
    inspector = inspect(db.engine)
    with db.engine.begin() as connection:
        for table in db.metadata.sorted_tables:
            known = {c["name"] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name not in known:
                    kind = column.type.compile(db.engine.dialect)
                    default = f" NOT NULL DEFAULT {column.server_default.arg}" if column.server_default else ""
                    connection.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN {column.name} {kind}{default}'))
        # Note unique de la première version, remplacée par les quatre critères du cours
        if "reliability" in {c["name"] for c in inspector.get_columns("source")}:
            connection.execute(text("ALTER TABLE source DROP COLUMN reliability"))
