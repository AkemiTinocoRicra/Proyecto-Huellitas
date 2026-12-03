-- Abrir en SSMS 22. Solo consultas; no modifica datos.
USE [Huellitas];
GO

SELECT DB_NAME() AS base_actual,
       CONVERT(nvarchar(128), SERVERPROPERTY('ServerName')) AS servidor;

SELECT nombre, aplicada_en AS aplicada_en_utc
FROM dbo.huellitas_migrations ORDER BY nombre;

-- Perfil: excluye hashes de contraseña y tokens.
SELECT id,nombre,apellidos,email,ubicacion,activo,creado_en AS creado_en_utc
FROM adopcion.usuarios ORDER BY id;

SELECT a.id,a.nombre,e.nombre AS especie,t.nombre AS tamano,a.estado,a.ubicacion,
       CONCAT_WS(N' ',u.nombre,u.apellidos) AS publicador
FROM adopcion.animales a
JOIN adopcion.usuarios u ON u.id=a.publicador_id
JOIN adopcion.especies e ON e.id=a.especie_id
JOIN adopcion.tamanos t ON t.id=a.tamano_id
ORDER BY a.id;

SELECT s.id,a.nombre AS mascota,
       CONCAT_WS(N' ',u.nombre,u.apellidos) AS solicitante,
       v.nombre AS tipo_vivienda,s.estado,s.creado_en AS fecha_solicitud_utc
FROM adopcion.solicitudes_adopcion s
JOIN adopcion.animales a ON a.id=s.animal_id
JOIN adopcion.usuarios u ON u.id=s.solicitante_id
JOIN adopcion.tipos_vivienda v ON v.id=s.tipo_vivienda_id
ORDER BY s.id;

SELECT m.id,m.solicitud_id,CONCAT_WS(N' ',u.nombre,u.apellidos) AS emisor,
       m.contenido,m.fecha_envio AS fecha_envio_utc
FROM adopcion.mensajes_chat m
JOIN adopcion.usuarios u ON u.id=m.emisor_id
ORDER BY m.id;

-- Catálogos: contienen opciones compartidas, aunque todavía no haya usuarios.
SELECT id,nombre FROM adopcion.especies ORDER BY id;
SELECT id,nombre FROM adopcion.tamanos ORDER BY id;
SELECT id,nombre FROM adopcion.tipos_vivienda ORDER BY id;

-- Las fotografías se guardan en disco; SQL conserva únicamente sus direcciones.
SELECT id,animal_id,orden,url FROM adopcion.fotos_animal ORDER BY animal_id,orden;
