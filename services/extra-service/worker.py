import os
import sys
import time
import math
import json
import signal
import sqlite3

# Intentar importar psycopg2 para el entorno Docker con PostgreSQL
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False

# Configuración de base de datos mediante variables de entorno
DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "unesco_db")
DB_USER = os.getenv("DB_USER", "unesco_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "UnescoSecurePass2026!")
POLL_INTERVAL = float(os.getenv("POLL_INTERVAL", "3.0"))

# Ruta a la base SQLite local para desarrollo/pruebas fuera de Docker
DEV_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "unesco_dev.db"))

# Bandera para apagado ordenado
running = True

def handle_shutdown(signum, frame):
    global running
    print(f"\n[WORKER] Señal {signum} recibida. Deteniendo worker ordenadamente...")
    running = False

signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcula la distancia de círculo máximo (en km) entre dos coordenadas geográficas."""
    R = 6371.0  # Radio medio de la Tierra en kilómetros
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def get_connection():
    """Conecta a PostgreSQL (entorno Docker) o SQLite (entorno local)."""
    # 1. Intentar conexión a PostgreSQL si psycopg2 está disponible
    if PSYCOPG2_AVAILABLE:
        try:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                cursor_factory=RealDictCursor,
                connect_timeout=3
            )
            return conn, "postgres"
        except Exception:
            pass

    # 2. Fallback a SQLite local si existe el archivo
    if os.path.exists(DEV_DB_PATH):
        conn = sqlite3.connect(DEV_DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn, "sqlite"

    raise RuntimeError("No se pudo conectar a PostgreSQL ni se encontró la base de datos local SQLite.")


def query_one(conn, db_type, sql, params=()):
    cur = conn.cursor()
    if db_type == "sqlite":
        sql = sql.replace("%s", "?")
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        return None
    return dict(row)


def query_all(conn, db_type, sql, params=()):
    cur = conn.cursor()
    if db_type == "sqlite":
        sql = sql.replace("%s", "?")
    cur.execute(sql, params)
    return [dict(r) for r in cur.fetchall()]


def execute_sql(conn, db_type, sql, params=()):
    cur = conn.cursor()
    if db_type == "sqlite":
        sql = sql.replace("%s", "?")
    cur.execute(sql, params)
    conn.commit()


def calculate_prestige_bonus(site: dict) -> float:
    """
    Calcula un bono de atracción patrimonial (en kilómetros de crédito de desvío)
    para priorizar maravillas mundiales emblemáticas (como Guiza, Alhambra, etc.)
    frente a sitios secundarios o menores.
    """
    bonus = 0.0
    year = site.get("date_inscribed") or 2020

    # 1. Antigüedad y prestigio histórico UNESCO (los hitos universales se catalogaron en las primeras décadas)
    if year <= 1982:
        bonus += 180.0  # Maravillas absolutas (Piramides de Guiza, Tikal, Galápagos, Chartres, etc.)
    elif year <= 1990:
        bonus += 120.0
    elif year <= 2000:
        bonus += 60.0

    # 2. Categoría Mixta (Cultural + Natural, las más singulares del mundo)
    if site.get("category") == "Mixed":
        bonus += 75.0

    # 3. Bienes transfronterizos de gran escala
    if site.get("transboundary"):
        bonus += 40.0

    # 4. Parques o complejos monumentales de gran extensión
    area = site.get("area_hectares") or 0.0
    if area > 10000:
        bonus += 35.0

    return bonus


def calculate_optimal_route(conn, db_type, job):
    """
    Calcula el itinerario óptimo entre dos patrimonios, seleccionando paradas
    intermedias combinando proximidad geográfica con relevancia patrimonial (Tourism Score).
    """
    job_id = job["id"]
    origin_id = job["origin_site_id"]
    dest_id = job["destination_site_id"]
    max_stops = job.get("max_stops", 4) or 4

    # 1. Obtener datos de origen y destino
    origin = query_one(conn, db_type, "SELECT id, name, country, latitude, longitude FROM heritage_sites WHERE id = %s", (origin_id,))
    dest = query_one(conn, db_type, "SELECT id, name, country, latitude, longitude FROM heritage_sites WHERE id = %s", (dest_id,))

    if not origin or not dest:
        raise ValueError(f"Sitio de origen ({origin_id}) o destino ({dest_id}) no encontrado.")

    direct_dist = haversine(origin["latitude"], origin["longitude"], dest["latitude"], dest["longitude"])
    selected_intermediates = []

    # 2. Si origen y destino son distintos, buscar paradas intermedias en el corredor
    if origin_id != dest_id and max_stops > 0:
        candidates = query_all(
            conn, db_type,
            "SELECT id, name, country, latitude, longitude, date_inscribed, category, area_hectares, transboundary FROM heritage_sites WHERE id NOT IN (%s, %s)",
            (origin_id, dest_id)
        )

        scored_candidates = []
        # Umbral máximo de desvío tolerable: proporcional a la ruta con tope razonable
        max_detour = max(min(direct_dist * 0.45, 600.0), 250.0)

        for c in candidates:
            d_orig = haversine(origin["latitude"], origin["longitude"], c["latitude"], c["longitude"])
            d_dest = haversine(c["latitude"], c["longitude"], dest["latitude"], dest["longitude"])
            detour = (d_orig + d_dest) - direct_dist

            if detour <= max_detour:
                # Calcular Tourism Score: Menor score = mejor parada
                # Un monumento prestigioso compensa kilómetros de desvío
                bonus = calculate_prestige_bonus(c)
                score = detour - bonus

                scored_candidates.append({
                    "site": c,
                    "d_orig": d_orig,
                    "detour": detour,
                    "score": score
                })

        # Ordenar por el mejor Tourism Score (sitios más icónicos y mejor ubicados)
        scored_candidates.sort(key=lambda x: x["score"])
        picked = scored_candidates[:max_stops]

        # Ordenar las paradas seleccionadas en progresión natural de origen a destino
        picked.sort(key=lambda x: x["d_orig"])
        selected_intermediates = [p["site"] for p in picked]

    # 3. Componer la secuencia completa de la ruta
    full_stops = [origin] + selected_intermediates
    if origin_id != dest_id:
        full_stops.append(dest)

    # 4. Calcular tramos y distancias acumuladas
    route_stops = []
    total_km = 0.0
    prev = None

    for idx, stop in enumerate(full_stops):
        leg_km = 0.0 if prev is None else haversine(prev["latitude"], prev["longitude"], stop["latitude"], stop["longitude"])
        total_km += leg_km
        route_stops.append({
            "stop_index": idx + 1,
            "id": stop["id"],
            "name": stop["name"],
            "country": stop["country"],
            "latitude": float(stop["latitude"]),
            "longitude": float(stop["longitude"]),
            "distance_from_prev_km": round(leg_km, 2)
        })
        prev = stop

    warning_msg = None
    if direct_dist > 3500.0:
        warning_msg = f"Trayecto de gran distancia transcontinental ({round(direct_dist):,} km). Se recomienda un itinerario regional para rutas terrestres."

    route_data = {
        "origin": {"id": origin["id"], "name": origin["name"]},
        "destination": {"id": dest["id"], "name": dest["name"]},
        "direct_distance_km": round(direct_dist, 2),
        "total_distance_km": round(total_km, 2),
        "intermediate_stops_count": len(selected_intermediates),
        "warning": warning_msg,
        "stops": route_stops
    }

    # 5. Guardar la ruta completada en la BBDD
    update_sql = """
        UPDATE itineraries
        SET status = 'COMPLETED',
            total_distance_km = %s,
            stops_count = %s,
            route_data = %s,
            completed_at = CURRENT_TIMESTAMP
        WHERE id = %s
    """
    execute_sql(conn, db_type, update_sql, (round(total_km, 2), len(route_stops), json.dumps(route_data), job_id))
    print(f"[WORKER] ✅ Itinerario #{job_id} ('{job['title']}') completado: {len(route_stops)} paradas, {total_km:.2f} km.")


def main():
    print("=" * 60)
    print(" UNESCO World Heritage Explorer - 3er Servicio (Worker)")
    print(" Módulo de Análisis Geoespacial y Optimización de Rutas")
    print("=" * 60)

    # Esperar conexión inicial
    conn = None
    db_type = None
    while running and conn is None:
        try:
            conn, db_type = get_connection()
            print(f"[WORKER] Conectado a la base de datos ({db_type.upper()}). Escuchando solicitudes...")
        except Exception as e:
            print(f"[WORKER] Esperando base de datos: {e}")
            time.sleep(2)

    # Bucle principal de procesamiento
    while running:
        try:
            # Buscar una tarea pendiente
            job = query_one(
                conn, db_type,
                "SELECT id, title, origin_site_id, destination_site_id, max_stops FROM itineraries WHERE status = 'PENDING' ORDER BY created_at ASC LIMIT 1"
            )

            if job:
                job_id = job["id"]
                print(f"\n[WORKER] 🚀 Procesando Itinerario #{job_id}: '{job['title']}'...")
                execute_sql(conn, db_type, "UPDATE itineraries SET status = 'PROCESSING' WHERE id = %s", (job_id,))

                try:
                    calculate_optimal_route(conn, db_type, job)
                except Exception as err:
                    print(f"[WORKER] ❌ Error en el cálculo del itinerario #{job_id}: {err}")
                    execute_sql(conn, db_type, "UPDATE itineraries SET status = 'FAILED' WHERE id = %s", (job_id,))

            time.sleep(POLL_INTERVAL)

        except Exception as loop_err:
            print(f"[WORKER] Advertencia en bucle: {loop_err}")
            time.sleep(POLL_INTERVAL)
            # Reintentar conexión si se cayó
            try:
                conn, db_type = get_connection()
            except Exception:
                pass

    if conn:
        conn.close()
    print("[WORKER] Servicio detenido correctamente.")


if __name__ == "__main__":
    main()

