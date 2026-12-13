import os
import sys
import time
import sqlite3
import unicodedata

# Configuración de PostgreSQL mediante variables de entorno
DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "unesco_db")
DB_USER = os.getenv("DB_USER", "unesco_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "UnescoSecurePass2026!")

# Comprobar si psycopg2 está disponible
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False

# Ruta a la BBDD SQLite local de desarrollo (fallback fuera de Docker)
DEV_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "unesco_dev.db"))


def norm_text(val):
    """Normaliza texto eliminando acentos/diacríticos y pasando a minúsculas para búsquedas flexibles."""
    if not val:
        return ""
    nfkd = unicodedata.normalize('NFKD', str(val))
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower().strip()


def get_postgres_connection(retries: int = 3, delay: float = 1.0, connect_timeout: int = 4):
    """Establece conexión con PostgreSQL con reintentos para soportar arranques en contenedor."""
    if not PSYCOPG2_AVAILABLE:
        raise RuntimeError("psycopg2 no está instalado.")

    last_err = None
    for attempt in range(1, retries + 1):
        try:
            return psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                dbname=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                cursor_factory=RealDictCursor,
                connect_timeout=connect_timeout
            )
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(delay)
    raise last_err


def get_sqlite_conn():
    conn = sqlite3.connect(DEV_DB_PATH)
    conn.row_factory = sqlite3.Row
    # Registrar función personalizada NORM para búsquedas insensibles a mayúsculas y acentos
    conn.create_function("NORM", 1, norm_text)
    return conn


def adapt_query_for_postgres(query: str):
    """Adapta sintaxis personalizada a PostgreSQL estándar."""
    return query.replace("NORM(", "LOWER(")


def adapt_query_for_sqlite(query: str):
    """Adapta sintaxis específica de PostgreSQL a SQLite para desarrollo local."""
    q = query.replace("ILIKE", "LIKE")
    q = q.replace("%s", "?")
    q = q.replace(
        "COUNT(*) FILTER (WHERE danger = TRUE)",
        "COALESCE(SUM(CASE WHEN danger = 1 OR danger = 'TRUE' THEN 1 ELSE 0 END), 0)"
    )
    return q


def execute_query(query: str, params: tuple = None, fetch_one: bool = False, retries: int = 2, connect_timeout: int = 4):
    """Ejecuta una consulta SELECT y retorna resultados como diccionarios."""
    if PSYCOPG2_AVAILABLE:
        try:
            conn = get_postgres_connection(retries=retries, delay=0.5, connect_timeout=connect_timeout)
            try:
                with conn.cursor() as cur:
                    cur.execute(adapt_query_for_postgres(query), params or ())
                    if fetch_one:
                        row = cur.fetchone()
                        return dict(row) if row else None
                    return [dict(r) for r in cur.fetchall()]
            finally:
                conn.close()
        except Exception as pg_err:
            # Si PostgreSQL falla pero existe la base SQLite de desarrollo local, usar fallback
            if os.path.exists(DEV_DB_PATH):
                pass
            else:
                raise pg_err

    # Fallback local SQLite (entorno de pruebas local sin Docker)
    if os.path.exists(DEV_DB_PATH):
        conn = get_sqlite_conn()
        try:
            adapted_query = adapt_query_for_sqlite(query)
            cur = conn.cursor()
            cur.execute(adapted_query, params or ())
            if fetch_one:
                row = cur.fetchone()
                return dict(row) if row else None
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    raise RuntimeError("No hay conexión con PostgreSQL ni base de datos SQLite disponible.")


def execute_statement(query: str, params: tuple = None) -> int:
    """Ejecuta un INSERT/UPDATE/DELETE con soporte para transacciones y RETURNING."""
    if PSYCOPG2_AVAILABLE:
        try:
            conn = get_postgres_connection(retries=2, delay=0.5)
            try:
                with conn.cursor() as cur:
                    cur.execute(query, params or ())
                    conn.commit()
                    if "RETURNING" in query.upper():
                        result = cur.fetchone()
                        return result["id"] if result else None
                    return cur.rowcount
            finally:
                conn.close()
        except Exception as pg_err:
            if os.path.exists(DEV_DB_PATH):
                pass
            else:
                raise pg_err

    # Fallback local SQLite
    if os.path.exists(DEV_DB_PATH):
        conn = get_sqlite_conn()
        try:
            has_returning = "RETURNING" in query.upper()
            cleaned_query = query
            if has_returning:
                cleaned_query = query.split("RETURNING")[0].strip()

            adapted_query = adapt_query_for_sqlite(cleaned_query)
            cur = conn.cursor()
            cur.execute(adapted_query, params or ())
            conn.commit()
            if has_returning:
                return cur.lastrowid
            return cur.rowcount
        finally:
            conn.close()

    raise RuntimeError("No hay conexión con PostgreSQL ni base de datos SQLite disponible.")
