"""Run only the new revision on disposable SQLite; compile PostgreSQL DDL offline."""
import importlib.util
from io import StringIO
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect


def revision():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/20261208_0017_food_log_custom_food.py"
    spec = importlib.util.spec_from_file_location("diary_image_revision", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upgrade_and_downgrade_preserve_existing_log_and_null_deleted_source(monkeypatch):
    engine = create_engine("sqlite://")
    migration = revision()
    with engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.exec_driver_sql("CREATE TABLE user_foods (id INTEGER PRIMARY KEY)")
        connection.exec_driver_sql("CREATE TABLE food_logs (id INTEGER PRIMARY KEY, food_id INTEGER, food_name TEXT, calories_kcal NUMERIC)")
        connection.exec_driver_sql("INSERT INTO food_logs VALUES (91, 7, 'Apple', 52)")
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        assert tuple(connection.exec_driver_sql("SELECT * FROM food_logs").one()) == (91, 7, "Apple", 52, None)
        connection.exec_driver_sql("INSERT INTO user_foods VALUES (8)")
        connection.exec_driver_sql("INSERT INTO food_logs VALUES (92, NULL, 'Personal food', 200, 8)")
        connection.exec_driver_sql("DELETE FROM user_foods WHERE id=8")
        assert tuple(connection.exec_driver_sql("SELECT food_name, calories_kcal, custom_food_id FROM food_logs WHERE id=92").one()) == ("Personal food", 200, None)
        migration.downgrade()
        assert "custom_food_id" not in {column["name"] for column in inspect(connection).get_columns("food_logs")}
        assert connection.exec_driver_sql("SELECT count(*) FROM food_logs").scalar_one() == 2
        assert connection.exec_driver_sql("SELECT calories_kcal FROM food_logs WHERE id=91").scalar_one() == 52
    engine.dispose()


def test_postgres_migration_is_additive_and_has_one_head(monkeypatch):
    sql = StringIO()
    migration = revision()
    context = MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": sql})
    monkeypatch.setattr(migration, "op", Operations(context))
    migration.upgrade()
    ddl = sql.getvalue()
    assert "ADD COLUMN custom_food_id INTEGER" in ddl
    assert "FOREIGN KEY(custom_food_id) REFERENCES user_foods (id) ON DELETE SET NULL" in ddl
    assert "DROP" not in ddl and "UPDATE" not in ddl
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    assert ScriptDirectory.from_config(config).get_heads() == ["20261208_0017"]
