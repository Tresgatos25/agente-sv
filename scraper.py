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

# Ahora sí, importar todo
import streamlit as st
import pandas as pd
from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import io

# Importar nuestro scraper
from scraper import buscar_empleo

# Configuración de página
st.set_page_config(page_title="AgenteSV", page_icon="🤖", layout="wide")

# Estilos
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
        background: #10b981;
        color: white;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Encabezado
st.markdown("""
<div class="main-header">
    <h1>🤖 AgenteSV</h1>
    <p>Inteligencia Artificial para el mercado salvadoreño</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.title("⚙️ Configuración")
tipo_busqueda = st.sidebar.selectbox(
    "🎯 Tipo de búsqueda",
    ["💼 Empleo", "💊 Precios Farmacias", "🏠 Bienes Raíces"]
)
st.sidebar.markdown("---")
fuentes = st.sidebar.multiselect(
    "Fuentes a rastrear",
    ["Computrabajo", "Tecoloco", "LinkedIn", "Indeed"],
    default=["Computrabajo", "Tecoloco"]
)

# Entrada principal
col1, col2 = st.columns([3, 1])
with col1:
    tema = st.text_input("¿Qué estás buscando?", placeholder="Ej: Regente de farmacia, Cajero...")
with col2:
    st.markdown("### 📊 Estadísticas")
    st.metric("Búsquedas hoy", "42")
    st.metric("Usuarios activos", "127")

# Botón de búsqueda
st.markdown("---")
if st.button("🚀 INICIAR BÚSQUEDA", type="primary", use_container_width=True):
    
    if not tema:
        st.error("⚠️ Por favor escribe qué estás buscando.")
        st.stop()
    
    if not fuentes:
        st.error("⚠️ Selecciona al menos una fuente.")
        st.stop()
    
    progreso = st.progress(0)
    estado = st.empty()
    resultados = []
    
    try:
        if "Empleo" in tipo_busqueda:
            estado.info("🕵️ Conectando con portales de empleo...")
            progreso.progress(30)
            
            resultados = buscar_empleo(tema, fuentes)
            
            progreso.progress(100)
            
            if resultados:
                estado.success(f"✅ ¡Búsqueda completada! Se encontraron {len(resultados)} ofertas.")
            else:
                estado.warning("⚠️ No se encontraron resultados. Los portales pueden estar bloqueando el acceso automático. Intenta con otras palabras clave.")
    
    except Exception as e:
        estado.error(f"❌ Error: {str(e)}")
    
    # Mostrar resultados
    if resultados:
        st.markdown("## 📋 Resultados encontrados")
        
        # Tabla
        df = pd.DataFrame(resultados)
        st.dataframe(df, use_container_width=True, height=300)
        
        # Tarjetas
        st.markdown("### 🎯 Vista detallada")
        for i, r in enumerate(resultados[:5], 1):
            with st.container():
                st.markdown(f"**{i}. {r['Puesto']}**")
                st.markdown(f"🏢 {r['Empresa']} | 📍 {r['Ubicación']} | 💰 {r['Salario']}")
                st.caption(f"Fuente: {r['Fuente']} | {r['Fecha']}")
                st.markdown("---")
        
        # Generar Word
        st.markdown("### 📄 Descargar reporte")
        
        doc = Document()
        titulo = doc.add_heading(f'REPORTE: {tema.upper()}', 0)
        titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph(f'Generado el {datetime.now().strftime("%d/%m/%Y %H:%M")}')
        doc.add_paragraph()
        doc.add_heading('Resultados', level=1)
        
        tabla = doc.add_table(rows=1, cols=3)
        tabla.style = 'Light Grid Accent 1'
        for i, texto in enumerate(["Puesto", "Empresa", "Fuente"]):
            tabla.rows[0].cells[i].text = texto
            tabla.rows[0].cells[i].paragraphs[0].runs[0].font.bold = True
        
        for r in resultados:
            fila = tabla.add_row().cells
            fila[0].text = r['Puesto']
            fila[1].text = r['Empresa']
            fila[2].text = r['Fuente']
        
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        st.download_button(
            label="⬇️ Descargar Reporte Word",
            data=buffer,
            file_name=f"Reporte_{tema.replace(' ', '_')}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary",
            use_container_width=True
        )

# Pie
st.markdown("---")
st.markdown("🇸🇻 **AgenteSV** - Hecho en El Salvador")
