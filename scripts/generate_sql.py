#!/usr/bin/env python3
"""
Script de utilidad: Generación del script SQL de inicialización a partir del dataset CSV.
Asignatura: Administración de Sistemas (UPV/EHU)
Dataset: UNESCO World Heritage Sites (tangibles) 2021
"""

import csv
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "whc-sites(tangibles)-2021.csv")
SQL_OUTPUT_PATH = os.path.join(BASE_DIR, "services", "db", "init", "02-populate-data.sql")


def clean_name(name: str) -> str:
    if not name:
        return ""
    # Eliminar etiquetas HTML embebidas en los nombres del dataset original
    s = re.sub(r"<br\s*/?>\s*<small>", " - ", name, flags=re.IGNORECASE)
    s = re.sub(r"</?[a-z0-9]+[^>]*>", "", s, flags=re.IGNORECASE)
    return s.strip()


def escape_sql(text: str) -> str:
    if text is None:
        return "NULL"
    cleaned = str(text).replace("'", "''").strip()
    return f"'{cleaned}'"


def parse_float(val: str):
    if not val or val.strip() == "":
        return "NULL"
    try:
        return str(float(val.strip()))
    except ValueError:
        return "NULL"


def parse_int(val: str):
    if not val or val.strip() == "":
        return "NULL"
    try:
        return str(int(val.strip()))
    except ValueError:
        return "NULL"


def parse_bool(val: str) -> str:
    if not val:
        return "FALSE"
    v = val.strip().lower()
    return "TRUE" if v in ("1", "true", "t", "yes") else "FALSE"


def generate_sql():
    if not os.path.exists(CSV_PATH):
        print(f"Error: No se encuentra el archivo CSV en {CSV_PATH}", file=sys.stderr)
        sys.exit(1)

    print(f"Leyendo dataset desde: {CSV_PATH}...")
    rows_processed = 0

    with open(CSV_PATH, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        sql_lines = [
            "-- ==============================================================================",
            "-- Script de carga de datos iniciales: 02-populate-data.sql",
            "-- Dataset oficial: UNESCO World Heritage Sites (tangibles)",
            "-- Generado automáticamente mediante scripts/generate_sql.py",
            "-- ==============================================================================",
            "",
            "INSERT INTO heritage_sites (",
            "    name, short_description, date_inscribed, danger, date_end,",
            "    longitude, latitude, area_hectares, category, country, region, iso_code, transboundary",
            ") VALUES"
        ]

        values_list = []
        for row in reader:
            name = escape_sql(clean_name(row.get("Name")))
            desc = escape_sql(row.get("short_description"))
            date_inscribed = parse_int(row.get("date_inscribed"))
            danger = parse_bool(row.get("danger"))
            date_end = parse_int(row.get("date_end"))
            longitude = parse_float(row.get("longitude"))
            latitude = parse_float(row.get("latitude"))
            area_hectares = parse_float(row.get("area_hectares"))
            category = escape_sql(row.get("category_long"))
            country = escape_sql(row.get("Country name"))
            region = escape_sql(row.get("Region"))
            iso_code = escape_sql(row.get("iso_code"))
            transboundary = parse_bool(row.get("transboundary"))

            values_list.append(
                f"({name}, {desc}, {date_inscribed}, {danger}, {date_end}, "
                f"{longitude}, {latitude}, {area_hectares}, {category}, {country}, {region}, {iso_code}, {transboundary})"
            )
            rows_processed += 1

        sql_lines.append(",\n".join(values_list) + ";")
        sql_lines.append("")
        sql_lines.append("-- Confirmación de carga")
        sql_lines.append("SELECT count(*) AS total_patrimonios_cargados FROM heritage_sites;")

    os.makedirs(os.path.dirname(SQL_OUTPUT_PATH), exist_ok=True)
    with open(SQL_OUTPUT_PATH, mode="w", encoding="utf-8") as out:
        out.write("\n".join(sql_lines) + "\n")

    print(f"Éxito: {rows_processed} registros procesados e insertados en {SQL_OUTPUT_PATH}")


if __name__ == "__main__":
    generate_sql()
