import sys
import os
import streamlit as st
import xarray as xr
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# --- ESCUDO DE SEGURIDAD ---
if "authentication_status" not in st.session_state or st.session_state["authentication_status"] is not True:
    st.warning("🔒 Por favor, inicia sesión en la página principal para acceder a esta función.")
    st.info("Ve a la pestaña 'App' en el menú lateral.")
    st.stop() # Esto detiene la ejecución del resto del código

ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ruta_raiz not in sys.path:
    sys.path.insert(0, ruta_raiz)

import config

st.set_page_config(page_title="Visualizador | CHIRPS", page_icon="🗺️", layout="wide")

if not st.session_state.get("authentication_status"):
    st.warning("⚠️ Inicia sesión.")
    st.stop()

st.title("🗺️ Explorador de Datos Climáticos")

# --- SIDEBAR DE FILTROS ---
with st.sidebar:
    st.header("🔍 Filtros de Visualización")
    default_indices = Path(config.DEFAULT_DATA_PATH).parent / "CHIRPS_INDICES"
    path_indices = st.text_input("Carpeta de índices:", value=str(default_indices))
    
    archivos = sorted(list(Path(path_indices).glob("*.nc")))
    if not archivos:
        st.info("No se hallaron archivos .nc")
        st.stop()
        
    archivo_sel = st.selectbox("Índice:", options=archivos, format_func=lambda x: x.name)

# --- CARGA Y MAPA ---
@st.cache_data
def load_data(path):
    return xr.open_dataset(path)

ds = load_data(archivo_sel)
var_name = list(ds.data_vars)[0]
años = ds.time.dt.year.values

col_map, col_ts = st.columns([1.2, 1])

with col_map:
    año_sel = st.select_slider("📅 Selecciona Año:", options=años)
    data_slice = ds[var_name].sel(time=f"{año_sel}-07-01", method="nearest")
    
    fig_map = px.imshow(
        data_slice,
        x=ds.longitude, y=ds.latitude,
        color_continuous_scale="magma", # Color más profesional
        title=f"Distribución Espacial - {var_name} ({año_sel})",
        origin='lower'
    )
    fig_map.update_layout(height=500, margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig_map, use_container_width=True)

with col_ts:
    st.write("") # Espaciador
    st.subheader("📈 Análisis de Punto")
    st.caption("Evolución temporal en coordenadas específicas")
    
    c1, c2 = st.columns(2)
    lon_p = c1.number_input("Lon:", value=float(ds.longitude.mean()), step=0.05)
    lat_p = c2.number_input("Lat:", value=float(ds.latitude.mean()), step=0.05)
    
    ts = ds[var_name].sel(longitude=lon_p, latitude=lat_p, method="nearest")
    df_ts = ts.to_dataframe().reset_index()
    df_ts['year'] = df_ts['time'].dt.year

    fig_ts = px.area(df_ts, x='year', y=var_name, title="Serie de Tiempo")
    fig_ts.update_traces(line_color='#7c3aed', fillcolor='rgba(124, 58, 237, 0.2)')
    fig_ts.update_layout(height=380)
    st.plotly_chart(fig_ts, use_container_width=True)

st.divider()
with st.expander("📄 Ver metadatos del archivo"):
    st.write(ds)