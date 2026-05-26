import sys
import os
import streamlit as st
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
from core.processor import IndicesProcessor

st.set_page_config(page_title="Cálculo de Índices | CHIRPS", page_icon="📈", layout="wide")

if not st.session_state.get("authentication_status"):
    st.warning("⚠️ Acceso denegado.")
    st.stop()

st.title("📈 Cálculo de Índices Climáticos")

# --- PANEL DE CONTROL ---
with st.container(border=True):
    c1, c2 = st.columns([1, 1])
    with c1:
        default_recortes = Path(config.DEFAULT_DATA_PATH).parent / "CHIRPS_RECORTE"
        input_path = st.text_input("📂 Carpeta de recortes:", value=str(default_recortes))
    with c2:
        output_path = st.text_input("💾 Guardar resultados en:", 
                                   value=str(Path(input_path).parent / "CHIRPS_INDICES"))

st.write("")
st.subheader("📊 Selección de Parámetros")
with st.container(border=True):
    opciones = list(config.INDICES.keys())
    indices_sel = st.multiselect(
        "Selecciona los índices a generar:",
        options=opciones,
        default=[opciones[0], opciones[1]] if len(opciones)>1 else opciones,
        help="Cada índice generará un archivo .nc independiente."
    )
    
    # Mostrar descripción breve de lo seleccionado
    if indices_sel:
        cols = st.columns(len(indices_sel))
        for i, idx in enumerate(indices_sel):
            cols[i].caption(f"**{idx}**: {config.INDICES[idx]}")

st.divider()

if st.button("🚀 Iniciar Procesamiento", type="primary", use_container_width=True):
    in_p, out_p = Path(input_path), Path(output_path)
    archivos_nc = sorted(list(in_p.glob("*.nc")))
    
    if not archivos_nc:
        st.error("❌ No se encontraron archivos para procesar.")
    else:
        with st.status("🧬 Ejecutando algoritmos climáticos...", expanded=True) as status:
            proc = IndicesProcessor(
                precip_var=config.PRECIP_VAR,
                ref_year_start=config.REF_YEAR_START,
                ref_year_end=config.REF_YEAR_END
            )
            
            def update_log(msg):
                st.write(msg)

            proc.process(archivos_nc, out_p, indices_sel, progress_cb=update_log)
            status.update(label="✅ Cálculo finalizado con éxito", state="complete")
        st.balloons()