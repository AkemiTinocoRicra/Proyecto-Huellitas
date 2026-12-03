-- Catálogos compartidos. Conserva los identificadores y los datos existentes.
-- Aplicar con huellitas-db; el ejecutor utiliza una única transacción.
CREATE TABLE adopcion.especies (
    id int IDENTITY(1,1) PRIMARY KEY,
    nombre nvarchar(80) NOT NULL CONSTRAINT especies_nombre_unico UNIQUE
);
CREATE TABLE adopcion.tamanos (
    id int IDENTITY(1,1) PRIMARY KEY,
    nombre nvarchar(20) NOT NULL CONSTRAINT tamanos_nombre_unico UNIQUE
);
CREATE TABLE adopcion.tipos_vivienda (
    id int IDENTITY(1,1) PRIMARY KEY,
    nombre nvarchar(100) NOT NULL CONSTRAINT tipos_vivienda_nombre_unico UNIQUE
);

-- También se incorporan valores históricos que no aparecen en los formularios.
INSERT INTO adopcion.especies(nombre)
SELECT especie FROM adopcion.animales
UNION SELECT N'Perro' UNION SELECT N'Gato' UNION SELECT N'Otro';
INSERT INTO adopcion.tamanos(nombre)
SELECT tamano FROM adopcion.animales
UNION SELECT N'Pequeño' UNION SELECT N'Mediano' UNION SELECT N'Grande';
INSERT INTO adopcion.tipos_vivienda(nombre)
SELECT tipo_vivienda FROM adopcion.solicitudes_adopcion
UNION SELECT N'Casa con jardín'
UNION SELECT N'Departamento con protección'
UNION SELECT N'Casa o departamento sin patio';

ALTER TABLE adopcion.animales ADD especie_id int NULL, tamano_id int NULL;
ALTER TABLE adopcion.solicitudes_adopcion ADD tipo_vivienda_id int NULL;
GO

UPDATE a SET especie_id=e.id,tamano_id=t.id
FROM adopcion.animales a
JOIN adopcion.especies e ON e.nombre=a.especie
JOIN adopcion.tamanos t ON t.nombre=a.tamano;
UPDATE s SET tipo_vivienda_id=v.id
FROM adopcion.solicitudes_adopcion s
JOIN adopcion.tipos_vivienda v ON v.nombre=s.tipo_vivienda;

-- NOT NULL y las claves foráneas impiden referencias incompletas o inexistentes.
ALTER TABLE adopcion.animales ALTER COLUMN especie_id int NOT NULL;
ALTER TABLE adopcion.animales ALTER COLUMN tamano_id int NOT NULL;
ALTER TABLE adopcion.solicitudes_adopcion ALTER COLUMN tipo_vivienda_id int NOT NULL;
ALTER TABLE adopcion.animales ADD
    CONSTRAINT animales_especie_fk FOREIGN KEY(especie_id) REFERENCES adopcion.especies(id),
    CONSTRAINT animales_tamano_fk FOREIGN KEY(tamano_id) REFERENCES adopcion.tamanos(id);
ALTER TABLE adopcion.solicitudes_adopcion ADD
    CONSTRAINT solicitudes_tipo_vivienda_fk FOREIGN KEY(tipo_vivienda_id) REFERENCES adopcion.tipos_vivienda(id);

DROP INDEX animales_estado_especie_idx ON adopcion.animales;
ALTER TABLE adopcion.animales DROP COLUMN especie,tamano;
ALTER TABLE adopcion.solicitudes_adopcion DROP COLUMN tipo_vivienda;
GO

CREATE INDEX animales_estado_especie_idx ON adopcion.animales(estado,especie_id);
CREATE INDEX animales_tamano_idx ON adopcion.animales(tamano_id);
CREATE INDEX solicitudes_tipo_vivienda_idx ON adopcion.solicitudes_adopcion(tipo_vivienda_id);
