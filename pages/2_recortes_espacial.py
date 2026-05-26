import sys
import os
import streamlit as st
from pathlib import Path

# --- ESCUDO DE SEGURIDAD ---
if "authentication_status" not in st.session_state or st.session_state["authentication_status"] is not True:
    st.warning("🔒 Por favor, inicia sesión en la página principal para acceder a esta función.")
    st.info("Ve a la pestaña 'App' en el menú lateral.")
    st.stop() # Esto detiene la ejecución del resto del código

# Configuración de rutas
ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ruta_raiz not in sys.path:
    sys.path.insert(0, ruta_raiz)

import config
from core.clipper import ClipperCHIRPS

st.set_page_config(page_title="Recorte Espacial | CHIRPS", page_icon="✂️", layout="wide")

if not st.session_state.get("authentication_status"):
    st.warning("⚠️ Acceso denegado.")
    st.stop()

# --- DISEÑO ---
st.title("✂️ Recorte Espacial (Clipper)")
st.markdown("Ajusta el área de interés para procesar únicamente la región necesaria.")

with st.container(border=True):
    col_path1, col_path2 = st.columns(2)
    with col_path1:
        input_path = st.text_input("📁 Directorio Origen (.nc):", value=str(config.DEFAULT_DATA_PATH))
    with col_path2:
        default_out = Path(input_path).parent / "CHIRPS_RECORTE"
        output_path = st.text_input("📂 Directorio Destino:", value=str(default_out))

st.write("")
col_coords, col_info = st.columns([1.5, 1])

with col_coords:
    st.subheader("🗺️ Definición de Coordenadas")
    with st.container(border=True):
        # Layout tipo brújula
        c_top, c_mid, c_bot = st.columns([1, 2, 1])
        with c_mid:
            lat_max = st.number_input("Norte (Lat Máx)", value=config.DEFAULT_LAT_MAX, format="%.2f")
        
        c_left, c_spacer, c_right = st.columns([1, 0.2, 1])
        with c_left:
            lon_min = st.number_input("Oeste (Lon Mín)", value=config.DEFAULT_LON_MIN, format="%.2f")
        with c_right:
            lon_max = st.number_input("Este (Lon Máx)", value=config.DEFAULT_LON_MAX, format="%.2f")
            
        with c_mid:
            lat_min = st.number_input("Sur (Lat Mín)", value=config.DEFAULT_LAT_MIN, format="%.2f")

with col_info:
    st.subheader("💡 Recomendaciones")
    st.info("""
    - El recorte reduce drásticamente el tiempo de cálculo de índices.
    - Los archivos resultantes pesarán aproximadamente un 80% menos.
    - Se omitirán archivos que ya existan en la carpeta destino.
    """)

st.divider()

if st.button("▶ Iniciar Procesamiento de Recorte", type="primary", use_container_width=True):
    in_p, out_p = Path(input_path), Path(output_path)
    
    if not in_p.exists():
        st.error(f"❌ Ruta de entrada no válida.")
    else:
        out_p.mkdir(parents=True, exist_ok=True)
        clipper = ClipperCHIRPS(lon_min, lon_max, lat_min, lat_max)
        archivos = sorted(list(in_p.glob("*.nc")))
        
        with st.status("🚀 Recortando archivos...", expanded=True) as status:
            for i, archivo in enumerate(archivos):
                st.write(f"Procesando: `{archivo.name}`")
                try:
                    clipper.clip_file(archivo, out_p / archivo.name)
                except Exception as e:
                    st.error(f"Error en {archivo.name}: {e}")
            status.update(label="✅ Recorte finalizado", state="complete")
        st.balloons()