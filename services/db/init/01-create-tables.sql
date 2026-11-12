-- ==============================================================================
-- Script de inicialización: 01-create-tables.sql
-- Base de datos: unesco_db
-- Asignatura: Administración de Sistemas
-- ==============================================================================

-- 1. Tabla principal de sitios del Patrimonio de la Humanidad (UNESCO)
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
    iso_code VARCHAR(50),
    transboundary BOOLEAN DEFAULT FALSE
);

-- Índices para optimizar filtros de búsqueda en la aplicación web
CREATE INDEX IF NOT EXISTS idx_heritage_sites_country ON heritage_sites(country);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_category ON heritage_sites(category);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_region ON heritage_sites(region);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_date ON heritage_sites(date_inscribed);
CREATE INDEX IF NOT EXISTS idx_heritage_sites_danger ON heritage_sites(danger);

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
