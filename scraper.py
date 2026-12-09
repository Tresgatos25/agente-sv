import requests
from bs4 import BeautifulSoup
import time
import re

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def limpiar_texto(texto):
    if not texto:
        return ""
    texto = re.sub(r'Postulado|Vista|Aplicar|Ver oferta|Nuevo', '', texto, flags=re.IGNORECASE)
    return texto.strip()

def es_relevante(titulo, query):
    """Filtra solo ofertas relacionadas con la búsqueda"""
    titulo_lower = titulo.lower()
    query_lower = query.lower()
    palabras_query = query_lower.split()
    
    # Debe contener al menos una palabra de la búsqueda
    return any(palabra in titulo_lower for palabra in palabras_query)

def buscar_empleo(query, fuentes):
    resultados = []
    query_url = query.lower().replace(" ", "-")
    
    # --- COMPUTRABAJO ---
    if "Computrabajo" in fuentes:
        try:
            url_busqueda = f"https://sv.computrabajo.com/empleos-de-{query_url}"
            response = requests.get(url_busqueda, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                ofertas = soup.find_all('article')
                
                for oferta in ofertas:
                    titulo_elem = oferta.find('h2')
                    if not titulo_elem:
                        continue
                    
                    titulo = limpiar_texto(titulo_elem.get_text())
                    
                    # FILTRO: Solo si es relevante para la búsqueda
                    if not es_relevante(titulo, query):
                        continue
                    
                    # Empresa: buscar en múltiples selectores
                    empresa = "No especificado"
                    empresa_elem = (
                        oferta.find('span', class_='company') or
                        oferta.find('a', class_='company') or
                        oferta.find('div', class_='iCompany') or
                        oferta.find('span', class_='iCompany')
                    )
                    if empresa_elem:
                        empresa = limpiar_texto(empresa_elem.get_text())
                    
                    # Link individual: buscar el href dentro de la tarjeta
                    url_individual = url_busqueda
                    link_elem = oferta.find('a', href=True)
                    if link_elem:
                        href = link_elem['href']
                        if href.startswith('/'):
                            url_individual = "https://sv.computrabajo.com" + href
                        elif href.startswith('http'):
                            url_individual = href
                    
                    # Ubicación
                    ubicacion = "El Salvador"
                    ubic_elem = oferta.find('span', class_='iLocation') or oferta.find('span', class_='location')
                    if ubic_elem:
                        ubicacion = limpiar_texto(ubic_elem.get_text())
                    
                    resultados.append({
                        "Puesto": titulo,
                        "Empresa": empresa,
                        "Ubicación": ubicacion,
                        "Fuente": "Computrabajo",
                        "Salario": "A convenir",
                        "Fecha": "Hoy",
                        "URL": url_individual
                    })
                    
                    if len(resultados) >= 5:
                        break
                        
                time.sleep(1)
        except Exception as e:
            print(f"Error Computrabajo: {e}")

    # --- TECOLOCO ---
    if "Tecoloco" in fuentes:
        try:
            url_busqueda = f"https://www.tecoloco.com.sv/empleos-de-{query_url}"
            response = requests.get(url_busqueda, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                ofertas = soup.find_all('div', class_='job-card') or soup.find_all('article')
                
                for oferta in ofertas:
                    titulo_elem = oferta.find('h2') or oferta.find('h3')
                    if not titulo_elem:
                        continue
                    
                    titulo = limpiar_texto(titulo_elem.get_text())
                    
                    if not es_relevante(titulo, query):
                        continue
                    
                    empresa = "No especificado"
                    empresa_elem = oferta.find('span', class_='company-name') or oferta.find('div', class_='company')
                    if empresa_elem:
                        empresa = limpiar_texto(empresa_elem.get_text())
                    
                    url_individual = url_busqueda
                    link_elem = oferta.find('a', href=True)
                    if link_elem:
                        href = link_elem['href']
                        if href.startswith('/'):
                            url_individual = "https://www.tecoloco.com.sv" + href
                        elif href.startswith('http'):
                            url_individual = href
                    
                    resultados.append({
                        "Puesto": titulo,
                        "Empresa": empresa,
                        "Ubicación": "El Salvador",
                        "Fuente": "Tecoloco",
                        "Salario": "No publicado",
                        "Fecha": "Reciente",
                        "URL": url_individual
                    })
                    
                    if len(resultados) >= 5:
                        break
                        
                time.sleep(1)
        except Exception as e:
            print(f"Error Tecoloco: {e}")

    return resultados
