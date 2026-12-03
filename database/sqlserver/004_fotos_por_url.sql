-- huellitas-db exporta primero las imágenes binarias a UPLOADS_DIRECTORY
-- dentro de esta misma transacción. No ejecutar este archivo aisladamente.
IF EXISTS (SELECT 1 FROM adopcion.fotos_animal WHERE contenido IS NOT NULL)
    THROW 51001, 'Exporta las fotos con uv run python -m backend.repositories.migrations.', 1;

-- Se conserva la columna anterior vacía para compatibilidad con consultas antiguas.
-- La nueva restricción impide volver a almacenar fotografías binarias en SQL.
ALTER TABLE adopcion.fotos_animal WITH CHECK ADD CONSTRAINT fotos_solo_url
    CHECK(contenido IS NULL AND url IS NOT NULL AND LEN(LTRIM(RTRIM(url))) > 0);
