# Modelo normalizado de Huellitas

Motor: SQL Server. Esquema: `adopcion`. Migración: `003_normalizar_catalogos.sql`.

El modelo anterior ya separaba usuarios, animales, fotos, solicitudes, mensajes,
sesiones y favoritos. La migración añade tres catálogos para centralizar las
opciones compartidas y proteger sus referencias. Tener textos repetidos por sí
solo no infringe la tercera forma normal; los catálogos también aportan control
de los valores permitidos y permiten mantener sus nombres en un único lugar.

## Tablas y dependencias

| Tabla | Clave primaria | Información que depende de la clave |
|---|---|---|
| usuarios | id | Nombre, apellidos, email único, hash de contraseña, contacto, ubicación y estado de la cuenta |
| especies | id | Nombre único de especie |
| tamanos | id | Nombre único del tamaño |
| tipos_vivienda | id | Nombre único del tipo de vivienda |
| animales | id | Publicador, especie_id, tamano_id, sexo, edad aproximada, historia, ubicación, cuidados y estado |
| fotos_animal | id | Animal, orden y URL; el par animal_id/orden es único. Desde la migración 004, contenido siempre es NULL |
| solicitudes_adopcion | id | Animal, solicitante, tipo_vivienda_id, entorno, motivación, estado y fechas |
| mensajes_chat | id | Solicitud, emisor, contenido y fechas |
| sesiones | token_hash | Usuario y vencimiento |
| favoritos | usuario_id, animal_id | Asociación sin atributos adicionales |

Los nombres de especie, tamaño y vivienda se obtienen mediante `JOIN`; ya no se
almacenan también en animales y solicitudes. Los identificadores existentes no
cambian. FastAPI mantiene los mismos nombres y tipos de campos en sus respuestas,
por lo que Angular puede seguir usando los formularios actuales.

## Formas normales

- **1FN:** cada fila tiene clave y cada campo representa un dato del modelo.
  Las fotos y los mensajes tienen sus propias filas. `temperamento` y
  `edad_aproximada` son descripciones libres; no se utilizan como listas de
  elementos consultables ni como valores numéricos para calcular edades.
- **2FN:** los atributos dependen de la clave completa. Favoritos tiene clave
  compuesta y no guarda el nombre del usuario ni el de la mascota.
- **3FN:** los datos descriptivos de un usuario se consultan en usuarios y los
  de los catálogos en sus tablas, sin copiarlos a las entidades relacionadas.
  La solicitud guarda las respuestas del hogar al momento de postular; no
  duplica el perfil de contacto del usuario.

Con las reglas actuales, estas dependencias permiten mantener el modelo en 3FN.
La ubicación de una mascota puede ser distinta a la del publicador. Los campos
vacunado, desparasitado y esterilizado son hechos independientes sobre el animal
y pueden seguir siendo booleanos. Sexo y estados permanecen como códigos
atómicos protegidos por `CHECK`; no requieren una tabla adicional para cumplir 3FN.

## Relaciones

```mermaid
erDiagram
    usuarios ||--o{ animales : publica
    especies ||--o{ animales : clasifica
    tamanos ||--o{ animales : clasifica
    animales ||--o{ fotos_animal : tiene
    usuarios ||--o{ solicitudes_adopcion : envia
    animales ||--o{ solicitudes_adopcion : recibe
    tipos_vivienda ||--o{ solicitudes_adopcion : describe
    solicitudes_adopcion ||--o{ mensajes_chat : contiene
    usuarios ||--o{ mensajes_chat : escribe
    usuarios ||--o{ sesiones : inicia
    usuarios ||--o{ favoritos : guarda
    animales ||--o{ favoritos : aparece
```

Las claves foráneas evitan referencias huérfanas. Se mantienen los índices que
permiten una sola solicitud aceptada por animal y evitan solicitudes activas
duplicadas del mismo usuario para el mismo animal.

## Aplicación y consulta

Desde `backend`, con `.env` configurado:

```powershell
uv sync
uv run python -m backend.repositories.migrations
```

El ejecutor aplica solo migraciones pendientes dentro de una transacción. No
volver a ejecutar manualmente `001_huellitas.sql` sobre una base existente.
La migración 003 incorpora las categorías históricas antes de sustituir los
textos por sus claves. Si falla un paso, se revierte la transacción.

Después, reiniciar FastAPI. En SSMS, actualizar Huellitas → Tablas. Para un
diagrama gráfico, crear un nuevo diagrama de base de datos y añadir las diez
tablas de `adopcion`. `dbo.huellitas_migrations` es una tabla técnica separada.
`sqlserver/consultas.sql` contiene los `JOIN` para mostrar nombres legibles.

Las opciones iniciales de los catálogos coinciden con los formularios. Para
ofrecer opciones nuevas también hay que actualizar la validación de FastAPI y
los formularios de Angular; insertar una fila en un catálogo no cambia la web.

## Verificación

Desde `backend`:

```powershell
uv run python -m pytest -q
```

Las pruebas funcionales utilizan exclusivamente una base terminada en `_test`.
La prueba de migración crea una base temporal con datos del esquema anterior,
aplica la migración, compara todos los registros y comprueba las restricciones;
después elimina únicamente esa base temporal.
