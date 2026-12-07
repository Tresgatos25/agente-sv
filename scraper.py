import requests
from bs4 import BeautifulSoup
import time

# Configuración para parecer un navegador real
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def buscar_empleo(query, fuentes):
    """
    Función principal que busca empleo.
    query: texto a buscar (ej: 'regente')
    fuentes: lista de fuentes (ej: ['Computrabajo'])
    """
    resultados = []
    query_url = query.lower().replace(" ", "-")
    
    # --- LÓGICA PARA COMPUTRABAJO ---
    if "Computrabajo" in fuentes:
        try:
            url = f"https://sv.computrabajo.com/empleos-de-{query_url}"
            print(f"Buscando en: {url}") # Esto aparecerá en los logs
            
            response = requests.get(url, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                # Buscamos todos los artículos de empleo
                ofertas = soup.find_all('article') 
                
                for oferta in ofertas[:5]: # Tomamos solo las primeras 5 para probar
                    titulo_elem = oferta.find('h2') or oferta.find('a')
                    empresa_elem = oferta.find('span', class_='company') or oferta.find('a')
                    
                    if titulo_elem:
                        resultados.append({
                            "Puesto": titulo_elem.get_text(strip=True),
                            "Empresa": empresa_elem.get_text(strip=True) if empresa_elem else "No especificado",
                            "Ubicación": "El Salvador",
                            "Fuente": "Computrabajo",
                            "Salario": "A convenir",
                            "Fecha": "Hoy",
                            "URL": url # Por ahora ponemos la URL de búsqueda
                        })
            time.sleep(1) # Pausa para no bloquearnos
        except Exception as e:
            print(f"Error en Computrabajo: {e}")

    return resultados
