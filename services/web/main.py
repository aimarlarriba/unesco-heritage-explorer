import os
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import db

app = FastAPI(
    title="UNESCO World Heritage Explorer",
    description="API y visualizador de sitios declarados Patrimonio de la Humanidad por la UNESCO.",
    version="1.0.0"
)

# Habilitar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelos Pydantic
class ItineraryRequest(BaseModel):
    title: Optional[str] = Field(default="Ruta personalizada", description="Nombre o título de la ruta")
    origin_site_id: int = Field(..., description="ID del sitio de origen")
    destination_site_id: int = Field(..., description="ID del sitio de destino")
    max_stops: int = Field(default=4, ge=1, le=10, description="Número máximo de paradas intermedias")


# Montar archivos estáticos
current_dir = os.path.dirname(os.path.abspath(__file__))
static_dir = os.path.join(current_dir, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def serve_index():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "UNESCO World Heritage Explorer API activa. Abre /docs para ver los endpoints."}


@app.get("/health", tags=["Salud del Sistema"])
def health_check():
    """Comprueba el estado del servicio web y la conectividad con la base de datos."""
    try:
        res = db.execute_query("SELECT 1 AS ok", fetch_one=True)
        if res and (res.get("ok") == 1 or list(res.values())[0] == 1):
            return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Base de datos no disponible: {str(e)}")
    return {"status": "unhealthy"}


@app.get("/api/sites", tags=["Patrimonios"])
def list_sites(
    search: Optional[str] = Query(None, description="Búsqueda por texto en nombre o país"),
    category: Optional[str] = Query(None, description="Filtrar por categoría (Cultural, Natural, Mixed)"),
    country: Optional[str] = Query(None, description="Filtrar por país"),
    region: Optional[str] = Query(None, description="Filtrar por región continental"),
    danger: Optional[bool] = Query(None, description="Filtrar sitios en peligro"),
    year_min: Optional[int] = Query(None, description="Año mínimo de inscripción"),
    year_max: Optional[int] = Query(None, description="Año máximo de inscripción"),
    limit: int = Query(2000, ge=1, le=5000),
    offset: int = Query(0, ge=0)
):
    """Lista todos los patrimonios que coincidan con los filtros seleccionados."""
    query = """
        SELECT id, name, date_inscribed, danger, longitude, latitude,
               category, country, region, iso_code, transboundary
        FROM heritage_sites
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (name ILIKE %s OR country ILIKE %s)"
        pattern = f"%{search.strip()}%"
        params.extend([pattern, pattern])

    if category:
        query += " AND category = %s"
        params.append(category.strip())

    if country:
        query += " AND country = %s"
        params.append(country.strip())

    if region:
        query += " AND region = %s"
        params.append(region.strip())

    if danger is not None:
        query += " AND danger = %s"
        params.append(1 if danger else 0)

    if year_min is not None:
        query += " AND date_inscribed >= %s"
        params.append(year_min)

    if year_max is not None:
        query += " AND date_inscribed <= %s"
        params.append(year_max)

    query += " ORDER BY date_inscribed ASC, name ASC LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    sites = db.execute_query(query, tuple(params))
    # Normalizar danger a boolean si viene como 1/0
    for s in sites:
        s["danger"] = bool(s.get("danger"))
        s["transboundary"] = bool(s.get("transboundary"))

    return {"total": len(sites), "sites": sites}


@app.get("/api/sites/{site_id}", tags=["Patrimonios"])
def get_site(site_id: int):
    """Retorna la ficha técnica detallada y descripción de un patrimonio."""
    query = "SELECT * FROM heritage_sites WHERE id = %s"
    site = db.execute_query(query, (site_id,), fetch_one=True)
    if not site:
        raise HTTPException(status_code=404, detail="Sitio no encontrado")
    site["danger"] = bool(site.get("danger"))
    site["transboundary"] = bool(site.get("transboundary"))
    return site


# ==============================================================================
# GESTIÓN Y CACHÉ PERSISTENTE DE IMÁGENES OFICIALES (WIKIPEDIA / WIKIMEDIA)
# ==============================================================================

WIKI_HEADERS = {
    "User-Agent": "UnescoWorldHeritageExplorer/1.0 (https://ehu.eus; student.project@ehu.eus)"
}

CATEGORY_FALLBACKS = {
    "Cultural": [
        "https://images.unsplash.com/photo-1548013146-72479768bada?w=800&q=80",
        "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800&q=80"
    ],
    "Natural": [
        "https://images.unsplash.com/photo-1426604966848-d7adac402bff?w=800&q=80",
        "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?w=800&q=80"
    ],
    "Mixed": [
        "https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=800&q=80",
        "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=800&q=80"
    ]
}

def fetch_wikipedia_images(raw_name: str, category: str = "Cultural", lat: float = None, lon: float = None):
    import urllib.request, urllib.parse, json

    clean_name = raw_name.split(",")[0].split("(")[0].strip()
    best_title = clean_name
    lead_img = None
    gallery = []

    # Estrategia 1: Wikipedia Search API para encontrar el artículo oficial exacto
    # (Resuelve redirecciones y nombres complejos como 'Old City of Dubrovnik' -> 'Dubrovnik')
    try:
        search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(clean_name)}&format=json"
        req = urllib.request.Request(search_url, headers=WIKI_HEADERS)
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            hits = data.get("query", {}).get("search", [])
            if hits:
                best_title = hits[0]["title"]
    except Exception:
        pass

    # Estrategia 2: Resumen oficial de Wikipedia con la foto de portada (Lead Image)
    try:
        sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(best_title)}"
        req = urllib.request.Request(sum_url, headers=WIKI_HEADERS)
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            lead_img = data.get("thumbnail", {}).get("source")
    except Exception:
        pass

    # Estrategia 3: GeoSearch por coordenadas si aún no tenemos foto
    if not lead_img and lat and lon:
        try:
            geo_url = f"https://en.wikipedia.org/w/api.php?action=query&list=geosearch&gscoord={lat}|{lon}&gsradius=10000&gslimit=1&format=json"
            req = urllib.request.Request(geo_url, headers=WIKI_HEADERS)
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                geos = data.get("query", {}).get("geosearch", [])
                if geos:
                    geo_title = geos[0]["title"]
                    sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(geo_title)}"
                    req2 = urllib.request.Request(sum_url, headers=WIKI_HEADERS)
                    with urllib.request.urlopen(req2, timeout=3) as resp2:
                        d2 = json.loads(resp2.read().decode("utf-8"))
                        lead_img = d2.get("thumbnail", {}).get("source")
                        if lead_img:
                            best_title = geo_title
        except Exception:
            pass

    # Estrategia 4: Galería de fotos adicionales del artículo oficial encontrado
    try:
        gallery_url = f"https://en.wikipedia.org/w/api.php?action=query&titles={urllib.parse.quote(best_title)}&generator=images&gimlimit=8&prop=imageinfo&iiprop=url&iiurlwidth=800&format=json"
        req = urllib.request.Request(gallery_url, headers=WIKI_HEADERS)
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for pid, p in pages.items():
                infos = p.get("imageinfo", [])
                if infos:
                    thumb = infos[0].get("thumburl") or infos[0].get("url")
                    if thumb and not thumb.lower().endswith((".svg", ".ogg", ".ogv", ".pdf", ".tif")):
                        gallery.append(thumb)
    except Exception:
        pass

    all_imgs = []
    if lead_img:
        all_imgs.append(lead_img)
    for g in gallery:
        if g not in all_imgs:
            all_imgs.append(g)

    # Estrategia 5: Fotografía de respaldo temática según categoría si Wikipedia no tiene imágenes
    if not all_imgs:
        fallbacks = CATEGORY_FALLBACKS.get(category, CATEGORY_FALLBACKS["Cultural"])
        all_imgs = list(fallbacks)
        lead_img = all_imgs[0]

    return {
        "lead": lead_img or (all_imgs[0] if all_imgs else None),
        "gallery": all_imgs[:6]
    }


@app.get("/api/sites/{site_id}/images", tags=["Multimedia"])
def get_site_images(site_id: int):
    """Retorna la foto principal y una galería de hasta 6 imágenes oficiales con caché en BBDD."""
    import json

    # 1. Consultar si ya está en la caché persistente de la BBDD
    cached = db.execute_query("SELECT lead_img, gallery_json FROM site_images WHERE site_id = %s", (site_id,), fetch_one=True)
    if cached and cached.get("lead_img"):
        gallery = []
        try:
            gallery = json.loads(cached["gallery_json"]) if isinstance(cached["gallery_json"], str) else (cached["gallery_json"] or [])
        except Exception:
            pass
        return {"lead": cached["lead_img"], "gallery": gallery}

    # 2. Obtener metadatos del sitio
    site = db.execute_query("SELECT name, category, latitude, longitude FROM heritage_sites WHERE id = %s", (site_id,), fetch_one=True)
    if not site:
        raise HTTPException(status_code=404, detail="Sitio no encontrado")

    res = fetch_wikipedia_images(
        site["name"],
        site.get("category", "Cultural"),
        site.get("latitude"),
        site.get("longitude")
    )

    # 3. Guardar en la tabla de BBDD persistente para futuras consultas instantáneas
    try:
        sql = """
            INSERT INTO site_images (site_id, lead_img, gallery_json)
            VALUES (%s, %s, %s)
            ON CONFLICT (site_id) DO UPDATE SET lead_img = EXCLUDED.lead_img, gallery_json = EXCLUDED.gallery_json
        """
        db.execute_statement(sql, (site_id, res["lead"], json.dumps(res["gallery"])))
    except Exception as e:
        print(f"Error guardando caché de imagen para sitio {site_id}:", e)

    return res


@app.get("/api/stats", tags=["Estadísticas"])
def get_stats():
    """Genera estadísticas agregadas de los patrimonios de la UNESCO."""
    totals = db.execute_query("""
        SELECT 
            COUNT(*) AS total_sites,
            COUNT(*) FILTER (WHERE danger = TRUE) AS sites_in_danger,
            COUNT(DISTINCT country) AS total_countries,
            MIN(date_inscribed) AS oldest_year,
            MAX(date_inscribed) AS newest_year
        FROM heritage_sites
    """, fetch_one=True)

    by_category = db.execute_query("""
        SELECT category, COUNT(*) as count 
        FROM heritage_sites 
        GROUP BY category 
        ORDER BY count DESC
    """)

    by_region = db.execute_query("""
        SELECT region, COUNT(*) as count 
        FROM heritage_sites 
        GROUP BY region 
        ORDER BY count DESC
    """)

    top_countries = db.execute_query("""
        SELECT country, COUNT(*) as count 
        FROM heritage_sites 
        GROUP BY country 
        ORDER BY count DESC 
        LIMIT 10
    """)

    return {
        "summary": totals,
        "categories": by_category,
        "regions": by_region,
        "top_countries": top_countries
    }


@app.get("/api/countries", tags=["Metadatos"])
def list_countries():
    """Retorna la lista de países presentes en el dataset para los filtros."""
    res = db.execute_query("SELECT DISTINCT country FROM heritage_sites WHERE country IS NOT NULL AND country != '' ORDER BY country ASC")
    return [row["country"] for row in res]


@app.get("/api/regions", tags=["Metadatos"])
def list_regions():
    """Retorna la lista de regiones continentales de la UNESCO."""
    res = db.execute_query("SELECT DISTINCT region FROM heritage_sites WHERE region IS NOT NULL AND region != '' ORDER BY region ASC")
    return [row["region"] for row in res]


@app.post("/api/itineraries", tags=["Itinerarios (3er Servicio)"], status_code=201)
def create_itinerary(req: ItineraryRequest):
    """Crea una solicitud de itinerario para que sea procesada por el 3er servicio."""
    origin = db.execute_query("SELECT id, name FROM heritage_sites WHERE id = %s", (req.origin_site_id,), fetch_one=True)
    destination = db.execute_query("SELECT id, name FROM heritage_sites WHERE id = %s", (req.destination_site_id,), fetch_one=True)

    if not origin or not destination:
        raise HTTPException(status_code=400, detail="Sitio de origen o destino inválido")

    title = req.title or f"Ruta: {origin['name'][:30]} -> {destination['name'][:30]}"

    query = """
        INSERT INTO itineraries (title, origin_site_id, destination_site_id, max_stops, status)
        VALUES (%s, %s, %s, %s, 'PENDING')
        RETURNING id
    """
    itinerary_id = db.execute_statement(query, (title, req.origin_site_id, req.destination_site_id, req.max_stops))

    return {
        "id": itinerary_id,
        "title": title,
        "status": "PENDING",
        "message": "Solicitud enviada al servicio de cálculo geoespacial."
    }


@app.get("/api/itineraries", tags=["Itinerarios (3er Servicio)"])
def list_itineraries():
    """Lista los itinerarios solicitados y su estado de cálculo."""
    query = """
        SELECT i.id, i.title, i.origin_site_id, o.name AS origin_name,
               i.destination_site_id, d.name AS destination_name,
               i.max_stops, i.status, i.total_distance_km, i.stops_count,
               i.created_at, i.completed_at
        FROM itineraries i
        JOIN heritage_sites o ON i.origin_site_id = o.id
        JOIN heritage_sites d ON i.destination_site_id = d.id
        ORDER BY i.created_at DESC
        LIMIT 20
    """
    return db.execute_query(query)


@app.get("/api/itineraries/{itinerary_id}", tags=["Itinerarios (3er Servicio)"])
def get_itinerary(itinerary_id: int):
    """Obtiene los detalles y coordenadas de la ruta calculada por el worker."""
    import json
    query = """
        SELECT i.*, 
               o.name AS origin_name, o.latitude AS origin_lat, o.longitude AS origin_lon,
               d.name AS destination_name, d.latitude AS destination_lat, d.longitude AS destination_lon
        FROM itineraries i
        JOIN heritage_sites o ON i.origin_site_id = o.id
        JOIN heritage_sites d ON i.destination_site_id = d.id
        WHERE i.id = %s
    """
    itinerary = db.execute_query(query, (itinerary_id,), fetch_one=True)
    if not itinerary:
        raise HTTPException(status_code=404, detail="Itinerario no encontrado")
    
    # Parsear route_data si viene como string JSON
    if isinstance(itinerary.get("route_data"), str):
        try:
            itinerary["route_data"] = json.loads(itinerary["route_data"])
        except Exception:
            pass
    return itinerary

