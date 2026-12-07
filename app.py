import subprocess
import sys

# TRUCO: Instalar librerías automáticamente si faltan
def instalar(paquete):
    try:
        __import__(paquete)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", paquete])

instalar('streamlit')
instalar('pandas')
instalar('requests')
instalar('bs4')
instalar('docx')
instalar('lxml')

# Importaciones principales
import streamlit as st
import pandas as pd
from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import io

# Importar nuestro motor de búsqueda
from scraper import buscar_empleo

# Configuración de la página
st.set_page_config(page_title="AgenteSV", page_icon="🤖", layout="wide")

# Estilos CSS personalizados
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
        color: white;
        padding: 2rem;
        border-radius: 10px;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton > button {
        background: #10b981 !important;
        color: white !important;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Encabezado Visual
st.markdown("""
<div class="main-header">
    <h1>🤖 AgenteSV</h1>
    <p>Inteligencia Artificial para el mercado laboral salvadoreño</p>
</div>
""", unsafe_allow_html=True)

# Barra Lateral
st.sidebar.title("⚙️ Configuración")
fuentes = st.sidebar.multiselect(
    "Fuentes a rastrear",
    ["Computrabajo", "Tecoloco"],
    default=["Computrabajo"]
)

# Entrada Principal
tema = st.text_input("¿Qué puesto buscas?", placeholder="Ej: Regente de farmacia, Cajero...")

# Botón de Acción
if st.button("🚀 INICIAR BÚSQUEDA", type="primary", use_container_width=True):
    
    if not tema:
        st.error("⚠️ Escribe un puesto para buscar.")
    elif not fuentes:
        st.error("⚠️ Selecciona al menos una fuente.")
    else:
        with st.spinner('🕵️ El agente está buscando en internet...'):
            try:
                resultados = buscar_empleo(tema, fuentes)
                
                if resultados:
                    st.success(f"✅ ¡Encontré {len(resultados)} ofertas!")
                    
                    # Mostrar Tabla
                    df = pd.DataFrame(resultados)
                    st.dataframe(df, use_container_width=True)
                    st.dataframe(df, use_container_width=True,
                    column_config={
                         "URL": st.column_config.LinkColumn("Ver Oferta") # Esto hace que la columna URL sea un botón clickeable
                     }
)
                    
                    # Generar Word
                    doc = Document()
                    doc.add_heading(f'Reporte: {tema}', 0)
                    tabla = doc.add_table(rows=1, cols=2)
                    tabla.style = 'Light Grid Accent 1'
                    hdr = tabla.rows[0].cells
                    hdr[0].text = 'Puesto'
                    hdr[1].text = 'Empresa'
                    
                    for r in resultados:
                        row = tabla.add_row().cells
                        row[0].text = r['Puesto']
                        row[1].text = r['Empresa']
                        
                    buffer = io.BytesIO()
                    doc.save(buffer)
                    buffer.seek(0)
                    
                    st.download_button(
                        label="📄 Descargar Reporte Word",
                        data=buffer,
                        file_name=f"Reporte_{tema}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    )
                else:
                    st.warning("⚠️ No se encontraron resultados exactos. Intenta con otro término.")
                    
            except Exception as e:
                st.error(f"❌ Ocurrió un error: {str(e)}")

st.markdown("---")
st.caption("🇸🇻 AgenteSV - Hecho en El Salvador")
