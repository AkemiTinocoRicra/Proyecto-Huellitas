# Base de datos de Huellitas

Motor activo: **SQL Server**. Instancia local: `localhost\SQLEXPRESS`.

- `sqlserver/001_huellitas.sql`: tablas, relaciones e índices.
- `sqlserver/002_retirar_historial_importacion.sql`: retira el registro auxiliar del traslado anterior.
- `sqlserver/003_normalizar_catalogos.sql`: separa especies, tamaños y tipos de vivienda conservando los registros existentes.
- `sqlserver/004_fotos_por_url.sql`: exige almacenar las fotos mediante URL. El ejecutor Python exporta primero los binarios a archivos; no ejecutar este SQL aisladamente.
- `sqlserver/consultas.sql`: consultas para abrir en SSMS 22.
- `NORMALIZACION.md`: explicación de las dependencias y diagrama de las relaciones actuales.

Desde `backend/`, con `.env` configurado:

```powershell
uv run huellitas-sqlserver
```

Crea `Huellitas` y `Huellitas_test` si faltan y aplica las migraciones. No elimina
datos ni carga ejemplos. Para aplicar solo migraciones: `uv run huellitas-db`.
Los cambios se registran con checksums en `dbo.huellitas_migrations`; no editar
archivos ya aplicados, sino agregar el siguiente archivo numerado.

Si Windows bloquea los ejecutables de entrada generados por Python, también se
pueden invocar sus módulos: `uv run python -m backend.repositories.sqlserver_setup`
y `uv run python -m backend.repositories.migrations`.

En SSMS, conectar con Autenticación de Windows y actualizar **Bases de datos →
Huellitas → Tablas**. Las tablas activas son:

- `adopcion.usuarios`
- `adopcion.animales`
- `adopcion.fotos_animal`
- `adopcion.solicitudes_adopcion`
- `adopcion.mensajes_chat`
- `adopcion.sesiones`
- `adopcion.favoritos`
- `adopcion.especies`
- `adopcion.tamanos`
- `adopcion.tipos_vivienda`

Los catálogos contienen las opciones de los formularios. Las cuentas y publicaciones
nuevas se crean desde la web. La migración 003 no elimina registros de usuarios.
`Huellitas_test` es independiente y se reserva para pruebas automatizadas.

Las fotografías se almacenan en `backend/uploads/mascotas/`, o en la carpeta
configurada mediante `UPLOADS_DIRECTORY`. SQL Server conserva la URL en
`adopcion.fotos_animal.url`; `contenido` queda en NULL. Los archivos se sirven en
`/api/uploads/mascotas/<identificador>.jpg` y las rutas anteriores `/api/fotos/<id>`
redirigen a la dirección actual.

La carpeta de imágenes está excluida de Git. Al respaldar o mover la aplicación,
conservar tanto la base SQL como la carpeta de imágenes. Un respaldo de SQL por
sí solo ya no contiene los archivos de las fotos.
