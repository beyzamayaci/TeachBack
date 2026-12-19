from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

import app.models  # noqa: F401
from app.core.database import Base

BACKEND = Path(__file__).resolve().parent.parent


@pytest.fixture()
def migrated_engine(tmp_path):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")
    yield create_engine(url), config
    command.downgrade(config, "base")


def test_migration_creates_exactly_the_model_schema(migrated_engine):
    engine, _ = migrated_engine
    migrated = inspect(engine)
    assert set(migrated.get_table_names()) - {"alembic_version"} == set(Base.metadata.tables)

    for name, table in Base.metadata.tables.items():
        columns = {c["name"]: c for c in migrated.get_columns(name)}
        assert set(columns) == {c.name for c in table.columns}, name
        for column in table.columns:
            assert columns[column.name]["nullable"] == column.nullable, f"{name}.{column.name}"
        model_indexes = {i.name for i in table.indexes}
        assert model_indexes <= {i["name"] for i in migrated.get_indexes(name)}, name
        model_fks = {(tuple(fk.parent.name for fk in c.elements), c.elements[0].column.table.name, c.ondelete) for c in table.foreign_key_constraints}
        db_fks = {
            (tuple(fk["constrained_columns"]), fk["referred_table"], (fk["options"].get("ondelete") or None))
            for fk in migrated.get_foreign_keys(name)
        }
        assert model_fks == db_fks, name
        model_uniques = {tuple(sorted(c.name for c in u.columns)) for u in table.constraints if u.__class__.__name__ == "UniqueConstraint"}
        db_uniques = {tuple(sorted(u["column_names"])) for u in migrated.get_unique_constraints(name)}
        assert model_uniques <= db_uniques | {tuple(sorted(i["column_names"])) for i in migrated.get_indexes(name) if i["unique"]}, name


def test_migration_downgrades_cleanly(migrated_engine):
    engine, config = migrated_engine
    command.downgrade(config, "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    command.upgrade(config, "head")  # the fixture's own downgrade runs afterwards
