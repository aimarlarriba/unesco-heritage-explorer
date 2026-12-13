-- ==============================================================================
-- Script de inicialización: 01-create-tables.sql
-- Base de datos: unesco_db
-- Asignatura: Administración de Sistemas
-- ==============================================================================

-- 1. Tabla principal de sitios del Patrimonio de la Humanidad (UNESCO)
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE OR REPLACE FUNCTION norm(t text) RETURNS text AS
$$ SELECT lower(public.unaccent(t)) $$ LANGUAGE sql STABLE;

CREATE TABLE IF NOT EXISTS heritage_sites (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    short_description TEXT,
    date_inscribed INTEGER NOT NULL,
    danger BOOLEAN DEFAULT FALSE,
    date_end INTEGER,
    longitude DOUBLE PRECISION NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    area_hectares DOUBLE PRECISION,
    category VARCHAR(50) NOT NULL,
    country VARCHAR(255) NOT NULL,
    region VARCHAR(100) NOT NULL,
    iso_code VARCHAR(100),
    transboundary BOOLEAN DEFAULT FALSE
);

-- Índices para optimizar filtros de búsqueda en la aplicación web
CREATE INDEX IF NOT EXISTS idx_heritage_sites_country ON heritage_sites(country);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_category ON heritage_sites(category);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_region ON heritage_sites(region);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_date ON heritage_sites(date_inscribed);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_danger ON heritage_sites(danger);

-- Compatibilidad de operadores boolean / integer (soporta filtros con danger = 1 o danger = TRUE)
CREATE OR REPLACE FUNCTION boolean_eq_int(b boolean, i integer) RETURNS boolean AS $$
SELECT b = (i <> 0);
$$ LANGUAGE sql IMMUTABLE;

CREATE OR REPLACE FUNCTION int_eq_boolean(i integer, b boolean) RETURNS boolean AS $$
SELECT (i <> 0) = b;
$$ LANGUAGE sql IMMUTABLE;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_operator WHERE oprname = '=' AND oprleft = 'boolean'::regtype AND oprright = 'integer'::regtype) THEN
        CREATE OPERATOR = (LEFTARG = boolean, RIGHTARG = integer, FUNCTION = boolean_eq_int, COMMUTATOR = =);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_operator WHERE oprname = '=' AND oprleft = 'integer'::regtype AND oprright = 'boolean'::regtype) THEN
        CREATE OPERATOR = (LEFTARG = integer, RIGHTARG = boolean, FUNCTION = int_eq_boolean, COMMUTATOR = =);
    END IF;
END $$;

-- 2. Tabla para el 3er Servicio (Worker de Itinerarios y Análisis Geoespacial)
CREATE TABLE IF NOT EXISTS itineraries (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    origin_site_id INTEGER REFERENCES heritage_sites(id) ON DELETE CASCADE,
    destination_site_id INTEGER REFERENCES heritage_sites(id) ON DELETE CASCADE,
    max_stops INTEGER DEFAULT 5,
    status VARCHAR(50) DEFAULT 'PENDING',
    total_distance_km DOUBLE PRECISION,
    stops_count INTEGER DEFAULT 0,
    route_data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_itineraries_status ON itineraries(status);

-- 3. Tabla de Caché Multimedia (Imágenes oficiales de Wikipedia y Wikimedia Commons)
CREATE TABLE IF NOT EXISTS site_images (
    site_id INTEGER PRIMARY KEY REFERENCES heritage_sites(id) ON DELETE CASCADE,
    lead_img TEXT,
    gallery_json JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);