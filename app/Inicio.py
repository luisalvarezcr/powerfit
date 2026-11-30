"""
Power Fit - Sistema de Costos
Pagina de inicio: presentacion de la empresa.
Ejecutar:  streamlit run Inicio.py
"""
import streamlit as st
import db
import utils as u

st.set_page_config(
    page_title="Power Fit · Sistema de Costos",
    page_icon=u.ICONO,
    layout="wide",
)
db.init_db()
u.aplicar_marca(st)

st.markdown("""
<style>
    .stApp { background: #0f1115; }
    section[data-testid="stSidebar"] { background: #171a21; }
    h1,h2,h3 { color: #e8ebf0; }
    .marca { font-size:1.4rem; font-weight:800; color:#ff5a1f; }
    .sub { color:#9aa3b2; font-size:.8rem; letter-spacing:.5px; }
    .hero {
        background: linear-gradient(135deg, rgba(255,90,31,.18), rgba(255,176,32,.10));
        border:1px solid #2a2f3a; border-radius:18px; padding:30px 34px; margin-bottom:22px;
    }
    .hero-top { display:flex; align-items:center; gap:22px; flex-wrap:wrap; }
    .hero-top img { width:120px; height:120px; flex-shrink:0; }
    .hero-top > div { flex:1; min-width:260px; }
    .hero h1 { font-size:2.2rem; margin-bottom:6px; }
    .hero p { color:#cdd3de; font-size:1.02rem; max-width:760px; }
    .card {
        background:#171a21; border:1px solid #2a2f3a; border-radius:14px;
        padding:18px 20px; height:100%;
    }
    .card h3 { color:#ffb020; font-size:1rem; margin-bottom:8px; }
    .card p, .card li { color:#cdd3de; font-size:.9rem; }
    .pill {
        display:inline-block; background:#232834; border:1px solid #2a2f3a;
        color:#e8ebf0; border-radius:20px; padding:4px 12px; margin:3px 4px 3px 0; font-size:.82rem;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar simple (sin filtros en la portada). El logo lo coloca u.aplicar_marca().
st.sidebar.markdown('<div class="sub">SISTEMA DE COSTOS</div>', unsafe_allow_html=True)
st.sidebar.divider()
st.sidebar.markdown("**Navegación**")
st.sidebar.caption(
    "Usá el menú de páginas (arriba) para ir al Estado de costos, "
    "Estado de resultados, Costeo por servicio, Captura de datos, "
    "Catálogo de insumos y Reportes.")
st.sidebar.divider()
st.sidebar.caption("El filtro de período está disponible en el Estado de costos "
                   "y el Estado de resultados, donde se realiza el análisis.")
st.sidebar.caption("¿Primera vez? Abrí el **Manual de uso**, al final del menú.")

# ---- HERO ----
st.markdown(f"""
<div class="hero">
  <div class="hero-top">
    <img src="data:image/png;base64,{u.logo_base64()}" alt="Logo Power Fit">
    <div>
      <h1>Power Fit</h1>
      <p>Centro de entrenamiento funcional y acondicionamiento físico en Heredia.
      Sesiones guiadas de 50 minutos con atención personalizada y grupos reducidos,
      complementadas con una barra de batidos y productos de nutrición.</p>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.subheader("Sistema de Contabilidad y Control de Costos")
st.write(
    "Esta aplicación implementa el sistema de costos de Power Fit bajo el método "
    "de **órdenes específicas** con **base real** y tasa predeterminada de costos "
    "indirectos. Permite registrar la operación, costear cada servicio y producto, "
    "y analizar la rentabilidad por centro de costo para la toma de decisiones.")

st.divider()

# ---- Identidad ----
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown("""
    <div class="card">
      <h3>Misión</h3>
      <p>Brindar entrenamiento personalizado y acompañamiento profesional que permita
      a cada persona mejorar su fuerza, movilidad, condición física y bienestar,
      generando cambios sostenibles en su calidad de vida.</p>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown("""
    <div class="card">
      <h3>Visión</h3>
      <p>Ser un referente en entrenamiento personalizado y transformación integral,
      creando una comunidad donde cada persona encuentre acompañamiento y motivación
      para alcanzar sus objetivos con salud e independencia.</p>
    </div>""", unsafe_allow_html=True)
with c3:
    st.markdown("""
    <div class="card">
      <h3>Valores</h3>
      <p>Personalización, empatía, respeto, disciplina, perseverancia, honestidad,
      compromiso y bienestar integral.</p>
    </div>""", unsafe_allow_html=True)

st.divider()

# ---- Centros de costo y equipo ----
c4, c5 = st.columns(2)
with c4:
    st.markdown("### Centros de costo")
    st.markdown("""
    - **01-G · Entrenamiento general** — membresías, pases y clases
    - **01-P · Entrenamiento personal** — sesiones personalizadas
    - **02 · Barra de batidos** — batidos, tés y productos de nutrición
    - **03 · Administración** — gestión y apoyo general (centro de apoyo)
    - **04 · Marketing y ventas** — publicidad y captación (centro de apoyo)
    """)
with c5:
    st.markdown("### Equipo")
    st.markdown("""
    - **Alexandra Torres** — Dueña / Dirección general y entrenamiento
    - **Erick Avellán** — Co-dueño / Marketing
    - **Shirley Artavia** — Entrenadora (martes y jueves)
    - **Carlos Cerdas** — Barra de batidos y limpieza
    - **Blanca Aragón** — Barra de batidos y limpieza
    """)

st.divider()
st.markdown("#### Base normativa")
st.markdown('<span class="pill">NIC 2 · Inventarios</span>'
            '<span class="pill">NIC 16 · Depreciación</span>'
            '<span class="pill">NIC 19 · Beneficios a empleados</span>'
            '<span class="pill">NIIF 15 · Ingresos</span>',
            unsafe_allow_html=True)

st.caption("Universidad Fidélitas · CP-460 Selección, Diseño e Implementación "
           "de un Sistema de Contabilidad de Costos · 2026")
