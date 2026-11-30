import base64
import os
import streamlit as st


def aplicar_estilo_global():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

.stApp {
    background-color: #06050A;
    background-image:
        radial-gradient(circle at 82% 18%, rgba(124, 31, 255, 0.16) 0%, transparent 42%),
        radial-gradient(circle at 12% 85%, rgba(91, 22, 197, 0.10) 0%, transparent 45%);
}

header[data-testid="stHeader"] {
    background: rgba(6, 5, 10, 0.75);
    backdrop-filter: blur(8px);
}

section[data-testid="stSidebar"] {
    background-color: #0A0812 !important;
    border-right: 1px solid rgba(124, 31, 255, 0.25);
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #0E0C18 !important;
    border: 1px solid rgba(124, 31, 255, 0.32) !important;
    border-radius: 16px !important;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.45);
}

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #151029 0%, #0D0B16 100%);
    border: 1px solid rgba(124, 31, 255, 0.35);
    padding: 16px 20px;
    border-radius: 14px;
    box-shadow: 0 4px 20px rgba(124, 31, 255, 0.08);
}

button[kind="primary"], div.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #6B15E8 0%, #8B2DF5 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 999px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.4rem !important;
    box-shadow: 0 0 18px rgba(124, 31, 255, 0.48) !important;
    transition: all 0.2s ease !important;
}

button[kind="primary"]:hover {
    box-shadow: 0 0 26px rgba(139, 45, 245, 0.75) !important;
    transform: translateY(-1px);
}

button[kind="secondary"], div.stButton > button[kind="secondary"] {
    background-color: #131022 !important;
    color: #EAE6F8 !important;
    border: 1px solid rgba(124, 31, 255, 0.35) !important;
    border-radius: 999px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}

button[kind="secondary"]:hover {
    border-color: #8B2DF5 !important;
    background-color: #1B1533 !important;
}

button[data-baseweb="tab"] {
    color: #9E98B3 !important;
    font-weight: 600 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #FFFFFF !important;
}

div[data-baseweb="tab-highlight"] {
    background-color: #7C1FFF !important;
    height: 3px !important;
    box-shadow: 0 0 10px #7C1FFF;
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
    background-color: #120F1F !important;
    border-color: rgba(124, 31, 255, 0.3) !important;
    border-radius: 10px !important;
}

div[data-testid="stDataFrame"] {
    border: 1px solid rgba(124, 31, 255, 0.28);
    border-radius: 14px;
    overflow: hidden;
}

.ff-kpi-card {
    border-radius: 16px;
    padding: 20px 22px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.4);
    margin-bottom: 10px;
}

.ff-kpi-roxo {
    background: linear-gradient(135deg, #2A1354 0%, #140B29 100%);
    border-color: rgba(139, 45, 245, 0.4);
}

.ff-kpi-verde {
    background: linear-gradient(135deg, #0D353B 0%, #091B20 100%);
    border-color: rgba(0, 229, 176, 0.35);
}

.ff-kpi-laranja {
    background: linear-gradient(135deg, #3F2112 0%, #1E1009 100%);
    border-color: rgba(255, 140, 36, 0.35);
}

.ff-kpi-icon {
    font-size: 1.65rem;
    margin-bottom: 10px;
    display: inline-block;
}

.ff-kpi-title {
    color: #B8B2CC;
    font-size: 0.88rem;
    font-weight: 500;
    margin-bottom: 4px;
}

.ff-kpi-value {
    color: #FFFFFF;
    font-size: 1.85rem;
    font-weight: 800;
    line-height: 1.15;
}

.ff-kpi-sub-roxo { color: #A855F7; font-size: 0.82rem; font-weight: 600; margin-top: 6px; }
.ff-kpi-sub-verde { color: #10B981; font-size: 0.82rem; font-weight: 600; margin-top: 6px; }
.ff-kpi-sub-laranja { color: #F97316; font-size: 0.82rem; font-weight: 600; margin-top: 6px; }
</style>
""", unsafe_allow_html=True)


def _imagem_para_base64(caminho_imagem):
    if not os.path.exists(caminho_imagem):
        return None
    ext = os.path.splitext(caminho_imagem)[1].lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }.get(ext, "image/png")

    with open(caminho_imagem, "rb") as f:
        dados = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{dados}"


def renderizar_logo(subtitulo="", caminho_logo="assets/logo.png", tamanho_px=76):
    badge = (
        '<span style="background:rgba(124,31,255,0.22); color:#B983FF; padding:4px 12px; '
        'border-radius:999px; font-size:0.72rem; font-weight:700; letter-spacing:0.06em; '
        'border:1px solid rgba(124,31,255,0.4); display:inline-block; margin-bottom:10px;">'
        'SISTEMA PARA PIZZARIAS</span><br>'
        if subtitulo == "badge" else ""
    )

    img_uri = _imagem_para_base64(caminho_logo)

    if img_uri:
        conteudo_logo = (
            f'<img src="{img_uri}" alt="Logo" '
            f'style="height:{tamanho_px}px; max-width:100%; width:auto; object-fit:contain; '
            f'filter: drop-shadow(0 0 12px rgba(124,31,255,0.45));" />'
        )
    else:
        conteudo_logo = (
            f'<div style="height:{tamanho_px}px; min-width:160px; max-width:220px; '
            f'border:1px dashed rgba(124,31,255,0.55); border-radius:12px; '
            f'background:rgba(124,31,255,0.08); display:flex; align-items:center; '
            f'justify-content:center; color:#9E98B3; font-size:0.78rem; padding:0 14px;">'
            f'Logo ({caminho_logo})'
            f'</div>'
        )

    html = f'<div style="margin-bottom:0.8rem;">{badge}{conteudo_logo}</div>'
    st.markdown(html, unsafe_allow_html=True)


def renderizar_kpi_card(titulo, valor, detalhe="", cor="roxo", icone="🛒"):
    html = (
        f'<div class="ff-kpi-card ff-kpi-{cor}">'
        f'<div class="ff-kpi-icon">{icone}</div>'
        f'<div class="ff-kpi-title">{titulo}</div>'
        f'<div class="ff-kpi-value">{valor}</div>'
        f'<div class="ff-kpi-sub-{cor}">{detalhe}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)