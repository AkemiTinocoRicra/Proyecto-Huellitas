"""Archivos públicos con nombre generado por el servidor y URL relativa."""

import logging
import os
from pathlib import Path
import re
from uuid import uuid4

from backend.services.errors import DomainError

URL_PREFIX = "/api/uploads/mascotas/"
logger = logging.getLogger(__name__)


class ImageStorage:
    def __init__(self, directory):
        self.directory = Path(directory).resolve() / "mascotas"

    def save(self, content, connection):
        filename = uuid4().hex + ".jpg"
        path = self.directory / filename
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                connection.on_rollback(lambda: self.remove(filename))
                output.write(content)
                output.flush()
                os.fsync(output.fileno())
        except OSError:
            raise DomainError(
                "No se pudo guardar la fotografía. Inténtalo nuevamente.", 503
            ) from None
        return URL_PREFIX + filename

    def path(self, filename):
        if not re.fullmatch(r"[0-9a-f]{32}\.jpg", filename):
            raise DomainError("No encontramos esta fotografía.", 404)
        path = self.directory / filename
        # Evita que un enlace simbólico pueda exponer un archivo ajeno.
        if path.is_symlink() or not path.is_file():
            raise DomainError("No encontramos esta fotografía.", 404)
        return path

    def remove(self, filename):
        if re.fullmatch(r"[0-9a-f]{32}\.jpg", filename):
            try:
                (self.directory / filename).unlink(missing_ok=True)
            except OSError:
                logger.error("No se pudo retirar una fotografía temporal.")


def export_legacy_photos(connection, directory):
    """Se ejecuta en la transacción de la migración 004; respeta IDs y bytes."""
    storage = ImageStorage(directory)
    while row := connection.execute("""SELECT TOP (1) id,contenido
        FROM adopcion.fotos_animal WITH (UPDLOCK,HOLDLOCK)
        WHERE contenido IS NOT NULL ORDER BY id""").fetchone():
        url = storage.save(bytes(row["contenido"]), connection)
        connection.execute(
            "UPDATE adopcion.fotos_animal SET contenido=NULL,url=? WHERE id=?",
            (url, row["id"]),
        )
