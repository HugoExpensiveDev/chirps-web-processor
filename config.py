"""
config.py — Configuración global del proyecto CHIRPS Processor.
Modifica aquí los valores por defecto sin tocar el resto del código.
"""

from pathlib import Path

# ── Rutas por defecto ──────────────────────────────────────────────────────────
DEFAULT_DATA_PATH = Path("/media/Satelites/UNPROCESSED/GABY_DATOS/CHIRPS/p25")

# ── Región de recorte (bounding box) ──────────────────────────────────────────
# Valores tomados del historial CDO de los archivos de referencia:
# cdo sellonlatbox,-135,-25,0,50
DEFAULT_LON_MIN: float = -135.0
DEFAULT_LON_MAX: float = -25.0
DEFAULT_LAT_MIN: float = 0.0
DEFAULT_LAT_MAX: float = 50.0

# ── Período de referencia para percentiles ─────────────────────────────────────
REF_YEAR_START: int = 1991
REF_YEAR_END:   int = 2020

# ── Nombre de la variable de precipitación en CHIRPS ──────────────────────────
PRECIP_VAR: str = "precip"

# ── Umbral de día húmedo (mm) ──────────────────────────────────────────────────
WET_DAY_THRESHOLD: float = 1.0

# ── Prefijo y sufijo para los nombres de archivo de salida ────────────────────
# Resultado final: {PREFIX}{clave}{SUFFIX}{year_start}-{year_end}.nc
# Ejemplo: NA_Chirps_pcp_daily_  +  cdd  +  _  → cdd_NA_Chirps_pcp_daily_1981-2020.nc
OUTPUT_PREFIX: str = "NA_Chirps_pcp_daily_"

# ── Catálogo de índices disponibles ───────────────────────────────────────────
# key        : identificador interno
# descripción: texto en la GUI
# nombre_nc  : prefijo del archivo de salida  (clave del archivo resultante)
INDICES: dict[str, str] = {
    "rx1day":  "Máximo de precipitación en 1 día          → rx1d_NA_Chirps_pcp_daily_*.nc",
    "timsum":  "Precipitación total acumulada              → pcptot_NA_Chirps_pcp_daily_*.nc",
    "cdd":     "Máximo de días secos continuos  (<1 mm)    → cdd_NA_Chirps_pcp_daily_*.nc",
    "cwd":     "Máximo de días húmedos continuos (≥1 mm)   → cwd_NA_Chirps_pcp_daily_*.nc",
    "r10mm":   "Días con precipitación > 10 mm             → r10_NA_Chirps_pcp_daily_*.nc",
    "r20mm":   "Días con precipitación > 20 mm             → r20_NA_Chirps_pcp_daily_*.nc",
    "r95p":    "Precip. acumulada sobre P95 (solo suma)    → R95p_NA_Chirps_pcp_daily_*.nc",
    "r99p":    "Precip. acumulada sobre P99 (solo suma)    → R99p_NA_Chirps_pcp_daily_*.nc",
    "rx5day":  "Máxima precipitación acumulada en 5 días   → rx5d_NA_Chirps_pcp_daily_*.nc",
}

# ── Mapeo: clave interna → prefijo del nombre de archivo de salida ────────────
# Basado en los nombres de los archivos de referencia entregados.
OUTPUT_FILENAMES: dict[str, str] = {
    "rx1day": "rx1d",
    "timsum": "pcptot",
    "cdd":    "cdd",
    "cwd":    "cwd",
    "r10mm":  "r10",
    "r20mm":  "r20",
    "r95p":   "R95p",
    "r99p":   "R99p",
    "rx5day": "rx5d",
}
