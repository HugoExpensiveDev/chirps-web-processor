"""
core/indices.py — Cálculo de índices climáticos de precipitación.

Implementación Python de los comandos CDO listados en los requerimientos:
  eca_rx1day, timsum, eca_cdd, eca_cwd, eca_r10mm, eca_r20mm,
  r95p, r99p, eca_rx5day

Cada función recibe un xr.Dataset de un año y devuelve un xr.DataArray
con dimensiones espaciales (sin dimensión temporal).
El ensamblado final a lo largo del tiempo se hace en processor.py.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable, List, Optional

import numpy as np
import xarray as xr

logger = logging.getLogger(__name__)

# ── Constantes ─────────────────────────────────────────────────────────────────
WET_THRESHOLD: float = 1.0   # mm — umbral día húmedo (ECA&D standard)
R10_THRESHOLD: float = 10.0  # mm
R20_THRESHOLD: float = 20.0  # mm


# ══════════════════════════════════════════════════════════════════════════════
#  Utilidad interna
# ══════════════════════════════════════════════════════════════════════════════

def _get_precip(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """
    Extrae la variable de precipitación del dataset.
    Prueba nombres alternativos si el nombre principal no existe.
    """
    for name in [var, "precipitation", "pr", "rain", "rainfall"]:
        if name in ds:
            return ds[name]
    raise KeyError(
        f"Variable de precipitación no encontrada. "
        f"Variables disponibles: {list(ds.data_vars)}"
    )


def _max_consecutive_run_1d(arr: np.ndarray) -> float:
    """
    Calcula el número máximo de valores True consecutivos en un array 1D.
    Usado internamente por calc_cdd / calc_cwd vía apply_ufunc.
    """
    arr = arr.astype(bool)
    if not np.any(arr):
        return 0.0
    # Padding para detectar bordes correctamente
    padded = np.concatenate(([False], arr, [False]))
    diff   = np.diff(padded.astype(np.int8))
    starts = np.where(diff == 1)[0]
    ends   = np.where(diff == -1)[0]
    return float(np.max(ends - starts))


# ══════════════════════════════════════════════════════════════════════════════
#  Índices individuales  (un año → un DataArray 2D)
# ══════════════════════════════════════════════════════════════════════════════

def calc_rx1day(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """Máximo de precipitación diaria en el período (mm). [eca_rx1day]"""
    da = _get_precip(ds, var)
    result = da.max(dim="time")
    result.attrs.update(long_name="Maximum 1-day precipitation", units="mm")
    return result


def calc_timsum(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """Precipitación total acumulada (mm). [timsum]"""
    da = _get_precip(ds, var)
    result = da.sum(dim="time")
    result.attrs.update(long_name="Total annual precipitation", units="mm")
    return result


def calc_cdd(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """
    Máximo de días secos continuos (precipitación < umbral). [eca_cdd]
    El umbral por defecto es 1 mm (estándar ECA&D).
    """
    da  = _get_precip(ds, var)
    dry = (da < WET_THRESHOLD).astype(float)

    result = xr.apply_ufunc(
        _max_consecutive_run_1d,
        dry,
        input_core_dims=[["time"]],
        vectorize=True,
        dask="parallelized",
        output_dtypes=[float],
    )
    result.attrs.update(long_name="Max consecutive dry days", units="days")
    return result


def calc_cwd(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """
    Máximo de días húmedos continuos (precipitación ≥ umbral). [eca_cwd]
    """
    da  = _get_precip(ds, var)
    wet = (da >= WET_THRESHOLD).astype(float)

    result = xr.apply_ufunc(
        _max_consecutive_run_1d,
        wet,
        input_core_dims=[["time"]],
        vectorize=True,
        dask="parallelized",
        output_dtypes=[float],
    )
    result.attrs.update(long_name="Max consecutive wet days", units="days")
    return result


def calc_r10mm(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """Número de días con precipitación > 10 mm. [eca_r10mm]"""
    da     = _get_precip(ds, var)
    result = (da > R10_THRESHOLD).sum(dim="time").astype(float)
    result.attrs.update(long_name="Days with precipitation > 10 mm", units="days")
    return result


def calc_r20mm(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """Número de días con precipitación > 20 mm. [eca_r20mm]"""
    da     = _get_precip(ds, var)
    result = (da > R20_THRESHOLD).sum(dim="time").astype(float)
    result.attrs.update(long_name="Days with precipitation > 20 mm", units="days")
    return result


def calc_rx5day(ds: xr.Dataset, var: str = "precip") -> xr.DataArray:
    """
    Máxima precipitación acumulada en ventana de 5 días. [eca_rx5day]
    Equivalente a: runsum,5 → timmax
    """
    da           = _get_precip(ds, var)
    rolling_sum  = da.rolling(time=5, min_periods=5).sum()
    result       = rolling_sum.max(dim="time")
    result.attrs.update(long_name="Max 5-day accumulated precipitation", units="mm")
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  Percentiles: r95p / r99p
# ══════════════════════════════════════════════════════════════════════════════

def compute_percentile_threshold(
    ref_files: List[Path],
    percentile: float,
    var: str = "precip",
    progress_cb: Optional[Callable[[str], None]] = None,
) -> xr.DataArray:
    """
    Calcula el umbral de percentil (P95 o P99) usando el período de referencia.

    Metodología ECA&D:
      - Solo se usan días húmedos (precip ≥ 1 mm) para el cálculo.
      - El percentil se calcula por punto de rejilla (espacialmente variable).

    Args:
        ref_files : Lista de archivos .nc del período de referencia (ej. 1991-2020).
        percentile: Valor del percentil (95 ó 99).
        var       : Nombre de la variable de precipitación.
        progress_cb: Callback opcional para logging en la GUI.

    Returns:
        DataArray 2D con el umbral en cada punto de rejilla.
    """
    _log(
        f"Calculando P{int(percentile)} con {len(ref_files)} año(s) de referencia...",
        progress_cb,
    )

    # Cargar todo el período de referencia concatenado en el tiempo
    ds_ref  = xr.open_mfdataset(ref_files, combine="by_coords")
    da_ref  = _get_precip(ds_ref, var)

    # Enmascarar días secos (solo días húmedos contribuyen al percentil)
    da_wet  = da_ref.where(da_ref >= WET_THRESHOLD)

    # Cuantil a lo largo del tiempo (skipna ignora días secos enmascarados)
    threshold = da_wet.quantile(percentile / 100.0, dim="time", skipna=True)
    threshold = threshold.drop_vars("quantile", errors="ignore")
    threshold.attrs.update(
        long_name=f"P{int(percentile)} wet-day precipitation threshold",
        units="mm",
        reference_files=str(len(ref_files)),
    )

    _log(f"P{int(percentile)} calculado correctamente.", progress_cb)
    ds_ref.close()
    return threshold


def calc_rXXp(
    ds: xr.Dataset,
    threshold: xr.DataArray,
    percentile: int,
    var: str = "precip",
) -> tuple[xr.DataArray, xr.DataArray]:
    """
    Calcula r95p o r99p para un año dado:
      1. Suma de precipitación en días que superan el umbral.
      2. Conteo de días que superan el umbral.

    Args:
        ds        : Dataset anual.
        threshold : Umbral por punto de rejilla (de compute_percentile_threshold).
        percentile: 95 ó 99.
        var       : Nombre de la variable.

    Returns:
        (pr_sum, pr_count) — ambos DataArrays 2D.
    """
    da     = _get_precip(ds, var)
    exceed = da > threshold

    pr_sum = da.where(exceed).sum(dim="time")
    pr_sum.attrs.update(
        long_name=f"Total precipitation above P{percentile}",
        units="mm",
    )

    pr_count = exceed.sum(dim="time").astype(float)
    pr_count.attrs.update(
        long_name=f"Days exceeding P{percentile}",
        units="days",
    )

    return pr_sum, pr_count


# ── Helper privado ─────────────────────────────────────────────────────────────
def _log(msg: str, cb: Optional[Callable[[str], None]]) -> None:
    logger.info(msg)
    if cb:
        cb(msg)
