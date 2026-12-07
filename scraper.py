import requests
from bs4 import BeautifulSoup
import time

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
}

def buscar_empleo(query, fuentes_seleccionadas):
    resultados = []
    query_url = query.lower().replace(" ", "-")
    
    if "Computrabajo" in fuentes_seleccionadas:
        try:
            url = f"https://sv.computrabajo.com/empleos-de-{query_url}"
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                # Buscamos artículos genéricos de empleo
                ofertas = soup.find_all('article') 
                for oferta in ofertas[:5]: # Limitamos a 5 para probar
                    titulo_elem = oferta.find('h2') or oferta.find('a')
                    empresa_elem = oferta.find('span', class_='company') or oferta.find('a')
                    
                    if titulo_elem:
                        resultados.append({
                            "Puesto": titulo_elem.get_text(strip=True),
                            "Empresa": empresa_elem.get_text(strip=True) if empresa_elem else "No especificado",
                            "Ubicación": "El Salvador",
                            "Fuente": "Computrabajo",
                            "Salario": "A convenir",
                            "Fecha": "Reciente"
                        })
            time.sleep(1)
        except Exception as e:
            print(f"Error Computrabajo: {e}")
            
    return resultados
