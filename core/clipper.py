"""
core/clipper.py — Recorte espacial robusto para archivos NetCDF.
"""

import xarray as xr
from pathlib import Path

class ClipperCHIRPS:
    def __init__(self, lon_min: float, lon_max: float, lat_min: float, lat_max: float):
        """
        Inicializa el clipper con validación de coordenadas.
        """
        # Validación de lógica de coordenadas
        if lon_min >= lon_max:
            raise ValueError(f"Error: Longitud Mínima ({lon_min}) debe ser menor que Máxima ({lon_max})")
        if lat_min >= lat_max:
            raise ValueError(f"Error: Latitud Mínima ({lat_min}) debe ser menor que Máxima ({lat_max})")
            
        self.lon_min = lon_min
        self.lon_max = lon_max
        self.lat_min = lat_min
        self.lat_max = lat_max

    def clip_file(self, input_path: Path, output_path: Path, precip_var: str = "precip"):
        """
        Recorta un solo archivo .nc y lo guarda de forma segura.
        """
        try:
            with xr.open_dataset(input_path) as ds:
                # Verificamos si las coordenadas existen en el archivo
                if 'latitude' not in ds.coords or 'longitude' not in ds.coords:
                    # Algunos archivos CHIRPS usan 'lat' y 'lon' en lugar del nombre largo
                    ds = ds.rename({'lat': 'latitude', 'lon': 'longitude'}) if 'lat' in ds.coords else ds

                # Realizar el recorte
                clipped = ds.sel(
                    longitude=slice(self.lon_min, self.lon_max),
                    latitude=slice(self.lat_min, self.lat_max)
                )

                # Verificación de robustez: ¿El recorte resultó en un mapa vacío?
                if clipped[precip_var].size == 0:
                    raise ValueError(f"El recorte para {input_path.name} resultó vacío. Verifica las coordenadas.")

                # Guardar el archivo
                clipped.to_netcdf(output_path)
                
        except Exception as e:
            raise Exception(f"Fallo al procesar {input_path.name}: {str(e)}")