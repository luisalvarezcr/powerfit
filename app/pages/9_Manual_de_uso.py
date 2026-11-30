"""Manual de uso: muestra el archivo MANUAL_DE_USO.md del repositorio (una sola fuente)."""
import streamlit as st

import db
import utils as u

st.set_page_config(page_title="Manual de uso · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)

RUTA = db.BASE_DIR / "MANUAL_DE_USO.md"

if RUTA.exists():
    texto = RUTA.read_text(encoding="utf-8")
    st.download_button("\u2b07 Descargar el manual", data=texto.encode("utf-8"),
                       file_name="Manual_de_uso_PowerFit.md", mime="text/markdown")
    st.markdown(texto)
else:
    st.error("No se encontró el archivo MANUAL_DE_USO.md en la carpeta de la aplicación.")
