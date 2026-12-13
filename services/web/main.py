import os
import re
import html
import mimetypes
from typing import Optional
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Registrar MIME types explícitos para evitar que Windows asocie .js a text/plain
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")

import db
from db import norm_text

# Mapeo de nombres comunes de países en español al estándar del dataset (inglés)
SPANISH_COUNTRY_SYNONYMS = {
    "espana": "Spain",
    "españa": "Spain",
    "francia": "France",
    "italia": "Italy",
    "alemania": "Germany",
    "reino unido": "United Kingdom",
    "inglaterra": "United Kingdom",
    "gran bretaña": "United Kingdom",
    "gran bretana": "United Kingdom",
    "estados unidos": "United States",
    "eeuu": "United States",
    "usa": "United States",
    "japon": "Japan",
    "japón": "Japan",
    "china": "China",
    "rusia": "Russian",
    "grecia": "Greece",
    "turquia": "Turkey",
    "turquía": "Turkey",
    "marruecos": "Morocco",
    "egipto": "Egypt",
    "mexico": "Mexico",
    "méxico": "Mexico",
    "peru": "Peru",
    "perú": "Peru",
    "brasil": "Brazil",
    "india": "India",
    "paises bajos": "Netherlands",
    "países bajos": "Netherlands",
    "holanda": "Netherlands",
    "suiza": "Switzerland",
    "austria": "Austria",
    "belgica": "Belgium",
    "bélgica": "Belgium",
    "suecia": "Sweden",
    "noruega": "Norway",
    "polonia": "Poland",
    "portugal": "Portugal",
    "canada": "Canada",
    "canadá": "Canada",
    "australia": "Australia",
    "argentina": "Argentina",
    "colombia": "Colombia",
    "chile": "Chile",
    "cuba": "Cuba",
    "ecuador": "Ecuador",
    "guatemala": "Guatemala",
    "bolivia": "Bolivia",
    "croacia": "Croatia",
    "jordania": "Jordan",
    "iran": "Iran",
    "irán": "Iran",
    "irak": "Iraq",
    "siria": "Syria",
    "tunez": "Tunisia",
    "túnez": "Tunisia",
    "argelia": "Algeria",
    "tailandia": "Thailand"
}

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

# Middleware para forzar no-cache en ficheros estáticos durante desarrollo
@app.middleware("http")
async def no_cache_static_middleware(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/static") or request.url.path == "/":
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

# Modelos Pydantic
class ItineraryRequest(BaseModel):
    title: Optional[str] = Field(default="Ruta personalizada", max_length=255, description="Nombre o título de la ruta")
    origin_site_id: int = Field(..., description="ID del sitio de origen")
    destination_site_id: int = Field(..., description="ID del sitio de destino")
    max_stops: int = Field(default=4, ge=1, le=10, description="Número máximo de paradas intermedias")


class ItineraryUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=255, description="Nuevo nombre o título de la ruta")
    origin_site_id: Optional[int] = Field(None, description="Nuevo ID del sitio de origen")
    destination_site_id: Optional[int] = Field(None, description="Nuevo ID del sitio de destino")
    max_stops: Optional[int] = Field(None, ge=1, le=10, description="Nuevo número de paradas")


# Función para sanitizar nombres de sitios (eliminar etiquetas HTML sucias del dataset)
def clean_site_name(raw_name: str) -> str:
    if not raw_name:
        return ""
    text = html.unescape(raw_name)
    text = re.sub(r'<br\s*/?>', ' - ', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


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


@app.get("/live", tags=["Salud del Sistema"])
def liveness_check():
    """Comprueba que el proceso HTTP de FastAPI está vivo sin consultar dependencias externas."""
    return {"status": "alive"}


@app.get("/health", tags=["Salud del Sistema"])
def health_check():
    """Comprueba el estado del servicio web y la conectividad con la base de datos."""
    try:
        res = db.execute_query("SELECT 1 AS ok", fetch_one=True, retries=1, connect_timeout=2)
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
        norm_q = norm_text(search)
        pattern = f"%{norm_q}%"
        
        # Comprobar si coincide con algún país en español
        matched_en_country = None
        for es_name, en_name in SPANISH_COUNTRY_SYNONYMS.items():
            if norm_q == es_name or (len(norm_q) >= 3 and es_name.startswith(norm_q)):
                matched_en_country = en_name
                break
        
        if matched_en_country:
            en_pattern = f"%{norm_text(matched_en_country)}%"
            query += " AND (NORM(name) LIKE %s OR NORM(country) LIKE %s OR NORM(country) LIKE %s)"
            params.extend([pattern, pattern, en_pattern])
        else:
            query += " AND (NORM(name) LIKE %s OR NORM(country) LIKE %s)"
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
        params.append(bool(danger))

    if year_min is not None:
        query += " AND date_inscribed >= %s"
        params.append(year_min)

    if year_max is not None:
        query += " AND date_inscribed <= %s"
        params.append(year_max)

    query += " ORDER BY date_inscribed ASC, name ASC LIMIT %s OFFSET %s"
    params.extend([limit, offset])

    sites = db.execute_query(query, tuple(params))
    # Normalizar campos y sanitizar nombres limpios
    for s in sites:
        s["name"] = clean_site_name(s.get("name", ""))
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
    site["name"] = clean_site_name(site.get("name", ""))
    site["danger"] = bool(site.get("danger"))
    site["transboundary"] = bool(site.get("transboundary"))
    return site


# ==============================================================================
# GESTIÓN Y CACHÉ PERSISTENTE DE IMÁGENES OFICIALES (WIKIPEDIA / WIKIMEDIA)
# ==============================================================================

WIKI_HEADERS = {
    "User-Agent": "UnescoWorldHeritageExplorer/1.0 (https://ehu.eus; student.project@ehu.eus)"
}

def fetch_wikipedia_images(raw_name: str, category: str = "Cultural", lat: float = None, lon: float = None):
    import urllib.request, urllib.parse, json

    clean_name = clean_site_name(raw_name)
    best_title = clean_name
    lead_img = None
    gallery = []

    # Estrategia 1: Wikipedia Search API para encontrar el artículo oficial exacto
    search_candidates = [clean_name]
    short_candidate = clean_name.split(",")[0].split(" - ")[0].split("(")[0].strip()
    if short_candidate and short_candidate != clean_name:
        search_candidates.append(short_candidate)

    for cand in search_candidates:
        try:
            search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(cand)}&format=json"
            req = urllib.request.Request(search_url, headers=WIKI_HEADERS)
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                hits = data.get("query", {}).get("search", [])
                if hits:
                    best_title = hits[0]["title"]
                    break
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

    # 3. Guardar en la tabla de BBDD persistente solo si se encontró fotografía válida
    if res.get("lead"):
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


@app.put("/api/itineraries/{itinerary_id}", tags=["Itinerarios (3er Servicio)"])
def update_itinerary(itinerary_id: int, req: ItineraryUpdateRequest):
    """Actualiza un itinerario. Si se modifican origen, destino o paradas, se vuelve a encolar para recálculo."""
    curr = db.execute_query("SELECT * FROM itineraries WHERE id = %s", (itinerary_id,), fetch_one=True)
    if not curr:
        raise HTTPException(status_code=404, detail="Itinerario no encontrado")

    new_title = req.title.strip() if req.title and req.title.strip() else curr["title"]
    new_origin = req.origin_site_id if req.origin_site_id is not None else curr["origin_site_id"]
    new_dest = req.destination_site_id if req.destination_site_id is not None else curr["destination_site_id"]
    new_stops = req.max_stops if req.max_stops is not None else curr["max_stops"]

    # Verificar existencia si cambiaron los sitios
    if new_origin != curr["origin_site_id"]:
        orig = db.execute_query("SELECT id FROM heritage_sites WHERE id = %s", (new_origin,), fetch_one=True)
        if not orig:
            raise HTTPException(status_code=400, detail="Sitio de origen inválido")
    if new_dest != curr["destination_site_id"]:
        dest = db.execute_query("SELECT id FROM heritage_sites WHERE id = %s", (new_dest,), fetch_one=True)
        if not dest:
            raise HTTPException(status_code=400, detail="Sitio de destino inválido")

    route_changed = (new_origin != curr["origin_site_id"] or 
                     new_dest != curr["destination_site_id"] or 
                     new_stops != curr["max_stops"])

    if route_changed:
        query = """
            UPDATE itineraries
            SET title = %s, origin_site_id = %s, destination_site_id = %s, max_stops = %s,
                status = 'PENDING', total_distance_km = NULL, stops_count = 0, route_data = NULL, completed_at = NULL
            WHERE id = %s
        """
        db.execute_statement(query, (new_title, new_origin, new_dest, new_stops, itinerary_id))
        msg = "Itinerario modificado y re-encolado en el 3er servicio para cálculo geoespacial."
    else:
        query = "UPDATE itineraries SET title = %s WHERE id = %s"
        db.execute_statement(query, (new_title, itinerary_id))
        msg = "Título del itinerario actualizado con éxito."

    return {
        "id": itinerary_id,
        "title": new_title,
        "status": "PENDING" if route_changed else curr["status"],
        "route_changed": route_changed,
        "message": msg
    }


@app.delete("/api/itineraries/{itinerary_id}", tags=["Itinerarios (3er Servicio)"])
def delete_itinerary(itinerary_id: int):
    """Elimina permanentemente un itinerario de la base de datos."""
    curr = db.execute_query("SELECT id FROM itineraries WHERE id = %s", (itinerary_id,), fetch_one=True)
    if not curr:
        raise HTTPException(status_code=404, detail="Itinerario no encontrado")
    db.execute_statement("DELETE FROM itineraries WHERE id = %s", (itinerary_id,))
    return {"message": "Itinerario eliminado correctamente", "id": itinerary_id}