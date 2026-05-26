"""
core/processor.py — Orquestador principal de índices climáticos.

Genera UN archivo .nc por índice, con nombre idéntico al formato de referencia:
    cdd_NA_Chirps_pcp_daily_1981-2020.nc
    rx1d_NA_Chirps_pcp_daily_1981-2020.nc
    R95p_NA_Chirps_pcp_daily_1981-2020.nc
    ...

r95p y r99p guardan SOLO la suma de precipitación (igual que el CDO de referencia).
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Callable, List, Optional

import pandas as pd
import xarray as xr

import config
from .indices import (
    calc_cdd,
    calc_cwd,
    calc_r10mm,
    calc_r20mm,
    calc_rx1day,
    calc_rx5day,
    calc_rXXp,
    calc_timsum,
    compute_percentile_threshold,
)

logger = logging.getLogger(__name__)


class IndicesProcessor:
    """
    Orquesta el cálculo anual de índices climáticos a partir de archivos CHIRPS.

    Salida: un archivo .nc por índice en output_dir, nombrado como:
        {prefijo}_{OUTPUT_PREFIX}{year_start}-{year_end}.nc
    Ejemplo: cdd_NA_Chirps_pcp_daily_1981-2020.nc

    Uso sin GUI:
        proc  = IndicesProcessor(ref_year_start=1991, ref_year_end=2020)
        files = sorted(Path("/datos/chirps_clip").glob("*.nc"))
        proc.process(files, Path("/datos/salida"), list(config.INDICES.keys()))
    """

    def __init__(
        self,
        precip_var: str = "precip",
        ref_year_start: int = 1991,
        ref_year_end: int = 2020,
    ) -> None:
        self.precip_var     = precip_var
        self.ref_year_start = ref_year_start
        self.ref_year_end   = ref_year_end

        self._threshold_95: Optional[xr.DataArray] = None
        self._threshold_99: Optional[xr.DataArray] = None

    # ──────────────────────────────────────────────────────────────
    #  API pública
    # ──────────────────────────────────────────────────────────────

    def process(
        self,
        input_files: List[Path],
        output_dir: Path,
        selected_indices: List[str],
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> List[Path]:
        """
        Calcula los índices seleccionados y guarda un .nc por índice.

        Args:
            input_files      : Archivos .nc anuales ordenados cronológicamente.
            output_dir       : Directorio donde se escriben los archivos de salida.
            selected_indices : Claves de los índices a calcular (ver config.INDICES).
            progress_cb      : Callback para reportar progreso a la GUI.

        Returns:
            Lista de rutas de los archivos .nc generados.
        """
        years = self._extract_years(input_files)
        year_start, year_end = years[0], years[-1]

        self._log(
            f"Archivos detectados: {len(input_files)} | Años: {year_start}–{year_end}",
            progress_cb,
        )

        output_dir.mkdir(parents=True, exist_ok=True)

        # ── 1. Pre-calcular percentiles si se necesitan ───────────────────────
        needs_95 = "r95p" in selected_indices
        needs_99 = "r99p" in selected_indices

        if needs_95 or needs_99:
            ref_files = self._filter_reference_files(input_files, years)
            if needs_95 and self._threshold_95 is None:
                self._threshold_95 = compute_percentile_threshold(
                    ref_files, 95, self.precip_var, progress_cb
                )
            if needs_99 and self._threshold_99 is None:
                self._threshold_99 = compute_percentile_threshold(
                    ref_files, 99, self.precip_var, progress_cb
                )

        # ── 2. Calcular índices año por año ───────────────────────────────────
        accum: dict[str, list[xr.DataArray]] = {k: [] for k in selected_indices}

        calc_map = {
            "rx1day": calc_rx1day,
            "timsum": calc_timsum,
            "cdd":    calc_cdd,
            "cwd":    calc_cwd,
            "r10mm":  calc_r10mm,
            "r20mm":  calc_r20mm,
            "rx5day": calc_rx5day,
        }

        for f, year in zip(input_files, years):
            self._log(f"[{year}] Procesando {f.name}...", progress_cb)

            with xr.open_dataset(f) as ds:
                for idx in selected_indices:
                    if idx in calc_map:
                        accum[idx].append(calc_map[idx](ds, self.precip_var))

                    elif idx == "r95p":
                        # Solo guardamos la SUMA (igual que el CDO de referencia)
                        s, _ = calc_rXXp(ds, self._threshold_95, 95, self.precip_var)
                        accum["r95p"].append(s)

                    elif idx == "r99p":
                        s, _ = calc_rXXp(ds, self._threshold_99, 99, self.precip_var)
                        accum["r99p"].append(s)

        # ── 3. Ensamblar y guardar un archivo por índice ──────────────────────
        time_coord  = pd.to_datetime([f"{y}-07-01" for y in years])
        output_files: list[Path] = []

        for idx in selected_indices:
            arrays = accum.get(idx, [])
            if not arrays:
                continue

            stacked = xr.concat(arrays, dim="time")
            stacked["time"] = time_coord

            # Nombre de variable dentro del NetCDF (igual que CDO)
            var_name = config.OUTPUT_FILENAMES[idx]
            stacked.name = var_name

            ds_out = stacked.to_dataset(name=var_name)
            ds_out.attrs.update(
                {
                    "title":            f"CHIRPS Annual Index — {idx}",
                    "source":           "chirps_processor — Python/xarray",
                    "reference_period": f"{self.ref_year_start}–{self.ref_year_end}",
                    "conventions":      "CF-1.8",
                    "history":          (
                        f"Calculated with chirps_processor. "
                        f"Years: {year_start}–{year_end}."
                    ),
                }
            )

            fname    = f"{var_name}_{config.OUTPUT_PREFIX}{year_start}-{year_end}.nc"
            out_path = output_dir / fname
            ds_out.to_netcdf(out_path)

            self._log(f"  ✓ Guardado: {fname}", progress_cb)
            output_files.append(out_path)

        self._log(
            f"\n✓ Proceso completado. {len(output_files)} archivo(s) generado(s) en:\n  {output_dir}",
            progress_cb,
        )
        return output_files

    # ──────────────────────────────────────────────────────────────
    #  Métodos internos
    # ──────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_years(files: List[Path]) -> list[int]:
        """
        Extrae el año de cada nombre de archivo buscando el primer número de 4 dígitos.
        Ejemplos:
          chirps-v2.0.1985.days_p25.nc → 1985
          NA_chirps-v2.0.1985.days_p25.nc → 1985
        """
        years = []
        for f in files:
            match = re.search(r"(\d{4})", f.stem)
            if not match:
                raise ValueError(
                    f"No se pudo extraer el año del archivo: {f.name}\n"
                    "El nombre debe contener 4 dígitos correspondientes al año."
                )
            years.append(int(match.group(1)))
        return years

    def _filter_reference_files(
        self, files: List[Path], years: list[int]
    ) -> List[Path]:
        """Filtra los archivos dentro del período de referencia para percentiles."""
        ref = [
            f for f, y in zip(files, years)
            if self.ref_year_start <= y <= self.ref_year_end
        ]
        if not ref:
            raise ValueError(
                f"No hay archivos para el período de referencia "
                f"{self.ref_year_start}–{self.ref_year_end}.\n"
                "Verifica que los datos cubran ese rango de años."
            )
        self._log(
            f"Período de referencia: {len(ref)} archivo(s) "
            f"({self.ref_year_start}–{self.ref_year_end})",
            None,
        )
        return ref

    @staticmethod
    def _log(msg: str, cb: Optional[Callable[[str], None]]) -> None:
        logger.info(msg)
        if cb:
            cb(msg)
