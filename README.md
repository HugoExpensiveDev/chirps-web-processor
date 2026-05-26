# CHIRPS Web Processor

Aplicacion en Streamlit para procesar datos climáticos CHIRPS, generar indices, recortar archivos NetCDF y visualizar resultados por mapa y serie temporal. El proyecto esta orientado a analisis de datos y automatizacion cientifica.

## Stack

- Python
- Streamlit
- streamlit-authenticator
- xarray
- NetCDF4 / h5netcdf
- Plotly
- Pandas
- NumPy
- SciPy
- PyYAML
- bcrypt

## Modulos

- `app.py`: pantalla principal y autenticacion
- `pages/2_recortes_espacial.py`: recorte espacial
- `pages/3_calculo_indices.py`: generacion de indices climaticos
- `pages/4_visualizador.py`: exploracion de mapas y series de tiempo
- `core/`: logica de procesamiento reutilizable
- `config.py`: rutas y parametros por defecto
- `config_auth.yaml` y `users.yaml`: acceso y credenciales

## Estructura

```txt
core/
pages/
app.py
config.py
config_auth.yaml
users.yaml
generar_claves.py
requeriments.txt
```

## Requisitos

- Python 3.11 o superior
- Dataset CHIRPS local en la ruta definida en `config.py`

## Como ejecutarlo

```bash
pip install -r requeriments.txt
streamlit run app.py
```

## Configuracion

- Ajusta `DEFAULT_DATA_PATH` en `config.py` si tus archivos estan en otra carpeta.
- Revisa `config_auth.yaml` y `users.yaml` si vas a cambiar usuarios.
- El proyecto trabaja con archivos `.nc` y genera resultados en carpetas separadas.

## Lo que resuelve

- Procesamiento de series climatologicas
- Recorte espacial de datos NetCDF
- Calculo de indices climaticos
- Visualizacion interactiva de productos procesados
- Acceso restringido por autenticacion

## Nota

Este repositorio funciona bien como pieza tecnica de portafolio para perfil de datos, automatizacion o analisis cientifico.
