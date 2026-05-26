import streamlit as st
import streamlit_authenticator as stauth
import yaml
from yaml.loader import SafeLoader
from pathlib import Path
import config

st.set_page_config(page_title="CVC-Tool | Lumivex", page_icon="🌍", layout="wide")

# --- UI PREMIUM LUMIVEX (ALTO CONTRASTE) ---
st.markdown(f"""
    <style>
    /* Ocultar elementos nativos de Streamlit que estorban */
    header {{visibility: hidden;}}
    #MainMenu {{visibility: hidden;}}
    
    .main .block-container {{
        padding-top: 80px !important;
        padding-bottom: 100px !important;
    }}

    /* NAVBAR VIOLETA NEÓN */
    .nav-bar {{
        position: fixed;
        top: 0; left: 0; width: 100%; height: 60px;
        background-color: #0e1117;
        display: flex; align-items: center; padding: 0 30px;
        z-index: 999999;
        border-bottom: 2px solid #7c3aed;
        box-shadow: 0px 4px 15px rgba(124, 58, 237, 0.3);
    }}
    
    .nav-title {{
        color: #ffffff; font-weight: 800; font-size: 20px;
        letter-spacing: 2px; font-family: 'Inter', sans-serif;
    }}

    /* FOOTER SÓLIDO */
    .footer {{
        position: fixed;
        bottom: 0; left: 0; width: 100%;
        background-color: #07090d;
        color: #ffffff;
        text-align: center;
        padding: 15px 0;
        font-size: 12px;
        border-top: 2px solid #7c3aed;
        z-index: 999999;
    }}

    .metric-card {{
        background-color: #161b22;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #30363d;
        border-left: 5px solid #7c3aed;
        transition: 0.3s;
    }}
    .metric-card:hover {{
        border-color: #7c3aed;
        transform: translateY(-5px);
    }}
    </style>
    
    <div class="nav-bar">
        <span class="nav-title">LUMIVEX <span style="color:#7c3aed;">AGENCY</span></span>
    </div>

    <div class="footer">
        <div style="color:#7c3aed; margin-bottom: 5px; font-weight: bold;">SERVICIOS • DEMOS • PROCESO</div>
        Desarrollado a mano en <b>Tepic, Nayarit</b>.<br>
        <span style="opacity: 0.6;">© 2026 Lumivex Agency. Todos los derechos reservados.</span>
    </div>
""", unsafe_allow_html=True)

# 2. CARGA DE CREDENCIALES
with open('config_auth.yaml') as file:
    config_auth = yaml.load(file, Loader=SafeLoader)

authenticator = stauth.Authenticate(
    config_auth['credentials'], config_auth['cookie']['name'],
    config_auth['cookie']['key'], config_auth['cookie']['expiry_days']
)

result = authenticator.login(location='main')

if result:
    name, authentication_status, username = result
else:
    authentication_status = st.session_state.get("authentication_status")

if authentication_status:
    with st.sidebar:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.write(f"👤 **{st.session_state.get('name')}**")
        authenticator.logout('Cerrar Sesión', 'main')
    
    st.title("🌍 Panel de Control CHIRPS")
    
    # Métricas
    path_raw = Path(config.DEFAULT_DATA_PATH)
    path_clip = path_raw.parent / "CHIRPS_RECORTE"
    path_ind = path_raw.parent / "CHIRPS_INDICES"
    def get_count(p): return len(list(p.glob("*.nc"))) if p.exists() else 0

    c1, c2, c3 = st.columns(3)
    with c1: st.markdown(f'<div class="metric-card"><div style="color:#7c3aed; font-size:12px; font-weight:bold;">ORIGINALES</div><div style="font-size:28px; font-weight:bold;">{get_count(path_raw)} años</div></div>', unsafe_allow_html=True)
    with c2: st.markdown(f'<div class="metric-card"><div style="color:#7c3aed; font-size:12px; font-weight:bold;">RECORTES</div><div style="font-size:28px; font-weight:bold;">{get_count(path_clip)} archivos</div></div>', unsafe_allow_html=True)
    with c3: st.markdown(f'<div class="metric-card" style="border-left-color:#10b981"><div style="color:#10b981; font-size:12px; font-weight:bold;">ÍNDICES</div><div style="font-size:28px; font-weight:bold;">{get_count(path_ind)} resultados</div></div>', unsafe_allow_html=True)

elif authentication_status is False:
    st.error('Error de acceso')
elif authentication_status is None:
    st.warning('🔑 Acceso exclusivo Lumivex Agency')