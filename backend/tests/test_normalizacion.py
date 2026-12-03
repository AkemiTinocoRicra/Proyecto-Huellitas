"""Verifica la transformación de una base anterior con datos, sin tocar Huellitas."""

import shutil
from uuid import uuid4

import pyodbc
import pytest

from backend.repositories.database import connect
from backend.repositories.migrations import SQL_DIRECTORY, migrate
from backend.repositories.sqlserver_setup import ensure_database, with_database


def test_migration_preserves_existing_records_and_historical_categories(settings, tmp_path):
    name = f"Huellitas_migracion_{uuid4().hex}_test"
    connection_string = with_database(settings.sqlserver_connection_string, name)
    ensure_database(settings.sqlserver_connection_string, name)
    try:
        for filename in ["001_huellitas.sql", "002_retirar_historial_importacion.sql"]:
            shutil.copyfile(SQL_DIRECTORY / filename, tmp_path / filename)
        migrate(connection_string, tmp_path)
        with connect(connection_string) as db:
            owner = db.execute("""INSERT adopcion.usuarios(nombre,email,password_hash)
                OUTPUT INSERTED.id VALUES (N'Prueba',N'migracion@example.com','hash-de-prueba')""").fetchone()["id"]
            adopter = db.execute("""INSERT adopcion.usuarios(nombre,email,password_hash)
                OUTPUT INSERTED.id VALUES (N'Prueba',N'adoptante@example.com','hash-de-prueba')""").fetchone()["id"]
            pet = db.execute("""INSERT adopcion.animales
                (publicador_id,nombre,especie,edad_aproximada,tamano,temperamento,historia,ubicacion)
                OUTPUT INSERTED.id VALUES (?,N'Conejito',N'Conejo',N'8 meses',N'Mini',N'Tranquilo',N'Historia anterior',N'Huancayo')""", (owner,)).fetchone()["id"]
            request = db.execute("""INSERT adopcion.solicitudes_adopcion
                (animal_id,solicitante_id,tipo_vivienda,motivacion)
                OUTPUT INSERTED.id VALUES (?,?,N'Casa rural',N'Motivación anterior')""", (pet, adopter)).fetchone()["id"]
            db.execute("INSERT adopcion.fotos_animal(animal_id,orden,contenido) VALUES (?,0,0x010203)", (pet,))
            db.execute("INSERT adopcion.favoritos(usuario_id,animal_id) VALUES (?,?)", (adopter, pet))
            db.execute("INSERT adopcion.mensajes_chat(solicitud_id,emisor_id,contenido) VALUES (?,?,N'Hola')", (request, owner))
            db.execute("INSERT adopcion.sesiones(token_hash,usuario_id,expira_en) VALUES (REPLICATE('a',64),?,DATEADD(day,1,SYSUTCDATETIME()))", (owner,))
            unchanged = ["usuarios", "fotos_animal", "solicitudes_adopcion", "mensajes_chat", "sesiones", "favoritos", "animales"]
            before = {table: db.execute(f"SELECT * FROM adopcion.{table}").fetchall() for table in unchanged}

        shutil.copyfile(SQL_DIRECTORY / "003_normalizar_catalogos.sql", tmp_path / "003_normalizar_catalogos.sql")
        migrate(connection_string, tmp_path)
        migrate(connection_string, tmp_path)  # Repetir el iniciador no duplica catálogos.
        with connect(connection_string) as db:
            for table in unchanged:
                if table == "animales":
                    expressions = ["e.nombre AS especie" if col == "especie" else "t.nombre AS tamano" if col == "tamano" else f"a.{col}" for col in before[table][0]]
                    query = "SELECT " + ",".join(expressions) + " FROM adopcion.animales a JOIN adopcion.especies e ON e.id=a.especie_id JOIN adopcion.tamanos t ON t.id=a.tamano_id"
                elif table == "solicitudes_adopcion":
                    expressions = ["v.nombre AS tipo_vivienda" if col == "tipo_vivienda" else f"s.{col}" for col in before[table][0]]
                    query = "SELECT " + ",".join(expressions) + " FROM adopcion.solicitudes_adopcion s JOIN adopcion.tipos_vivienda v ON v.id=s.tipo_vivienda_id"
                else:
                    query = f"SELECT * FROM adopcion.{table}"
                assert db.execute(query).fetchall() == before[table]
            for table in ["especies", "tamanos", "tipos_vivienda"]:
                assert db.execute(f"SELECT COUNT(*) total FROM adopcion.{table}").fetchone()["total"] == 4
            assert db.execute("SELECT COUNT(*) total FROM sys.foreign_keys WHERE name IN ('animales_especie_fk','animales_tamano_fk','solicitudes_tipo_vivienda_fk') AND is_disabled=0 AND is_not_trusted=0").fetchone()["total"] == 3

        for statement in [
            "UPDATE adopcion.animales SET especie_id=-1",
            "UPDATE adopcion.animales SET tamano_id=-1",
            "UPDATE adopcion.solicitudes_adopcion SET tipo_vivienda_id=-1",
            "INSERT adopcion.especies(nombre) VALUES (N'Perro')",
        ]:
            with pytest.raises(pyodbc.IntegrityError):
                with connect(connection_string) as db:
                    db.execute(statement)
        with connect(connection_string) as db:
            columns = db.execute("SELECT name FROM sys.columns WHERE object_id=OBJECT_ID(N'adopcion.animales')").fetchall()
            assert not {"especie", "tamano"} & {col["name"] for col in columns}

        # La exportación conserva IDs, orden y bytes; un fallo revierte SQL y archivos.
        uploads = tmp_path / "uploads"
        migration = SQL_DIRECTORY / "004_fotos_por_url.sql"
        target = tmp_path / migration.name
        target.write_text(migration.read_text(encoding="utf-8") +
                          "\nGO\nTHROW 51002, 'Fallo de prueba', 1;", encoding="utf-8")
        with pytest.raises(pyodbc.Error):
            migrate(connection_string, tmp_path, uploads_directory=uploads)
        assert not list(uploads.rglob("*.jpg"))
        with connect(connection_string) as db:
            assert db.execute("SELECT * FROM adopcion.fotos_animal").fetchall() == before["fotos_animal"]

        shutil.copyfile(migration, target)
        migrate(connection_string, tmp_path, uploads_directory=uploads)
        migrate(connection_string, tmp_path, uploads_directory=uploads)
        with connect(connection_string) as db:
            photo = db.execute("SELECT * FROM adopcion.fotos_animal").fetchone()
            assert photo["id"] == before["fotos_animal"][0]["id"]
            assert photo["animal_id"] == pet and photo["orden"] == 0
            assert photo["contenido"] is None
            assert (uploads / "mascotas" / photo["url"].rsplit("/", 1)[-1]).read_bytes() == bytes(before["fotos_animal"][0]["contenido"])
        assert len(list(uploads.rglob("*.jpg"))) == 1
        with pytest.raises(pyodbc.IntegrityError):
            with connect(connection_string) as db:
                db.execute("UPDATE adopcion.fotos_animal SET url=NULL,contenido=0x010203")
    finally:
        # Base creada exclusivamente por esta prueba, con identificador aleatorio.
        master = pyodbc.connect(with_database(settings.sqlserver_connection_string, "master"), autocommit=True)
        try:
            master.execute(f"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
            master.execute(f"DROP DATABASE [{name}]")
        finally:
            master.close()
