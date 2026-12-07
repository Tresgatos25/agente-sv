import subprocess
import sys

# Forzar instalación de librerías en Streamlit Cloud
def instalar(paquete):
    try:
        __import__(paquete)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", paquete])

instalar('beautifulsoup4')
instalar('lxml')
instalar('requests')
instalar('pandas')
instalar('python-docx')

# --- FIN DEL TRUCO MÁGICO ---
