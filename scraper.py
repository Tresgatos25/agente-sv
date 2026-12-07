import requests
from bs4 import BeautifulSoup
import time
import random

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'es-ES,es;q=0.9'
}

def buscar_empleo(query, fuentes_seleccionadas):
    resultados = []
    query_url = query.lower().replace(" ", "-")
    
    if "Computrabajo" in fuentes_seleccionadas:
        try:
            url = f"https://sv.computrabajo.com/empleos-de-{query_url}"
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                ofertas = soup.find_all('article')
                for oferta in ofertas[:10]:
                    titulo_elem = oferta.find('h2') or oferta.find('a')
                    empresa_elem = oferta.find('a', class_='company') or oferta.find('span')
                    if titulo_elem:
                        titulo = titulo_elem.get_text(strip=True)
                        resultados.append({
                            "Puesto": titulo,
                            "Empresa": empresa_elem.get_text(strip=True) if empresa_elem else "No especificado",
                            "Ubicación": "El Salvador",
                            "Fuente": "Computrabajo",
                            "Salario": "A convenir",
                            "Fecha": "Reciente",
                            "URL": url
                        })
            time.sleep(2)
        except Exception as e:
            print(f"Error Computrabajo: {e}")
    
    if "Tecoloco" in fuentes_seleccionadas:
        try:
            url = f"https://www.tecoloco.com.sv/empleos-de-{query_url}"
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                ofertas = soup.find_all('div', class_='job-card') or soup.find_all('article')
                for oferta in ofertas[:10]:
                    titulo_elem = oferta.find('h2') or oferta.find('h3')
                    if titulo_elem:
                        titulo = titulo_elem.get_text(strip=True)
                        resultados.append({
                            "Puesto": titulo,
                            "Empresa": "No especificado",
                            "Ubicación": "El Salvador",
                            "Fuente": "Tecoloco",
                            "Salario": "No publicado",
                            "Fecha": "Reciente",
                            "URL": url
                        })
            time.sleep(2)
        except Exception as e:
            print(f"Error Tecoloco: {e}")
    
    return resultados
