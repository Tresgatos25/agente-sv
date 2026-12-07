import requests
from bs4 import BeautifulSoup
import time
import random
import re

# Headers para simular un navegador real y evitar bloqueos básicos
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8'
}

def buscar_empleo(query, fuentes_seleccionadas):
    """
    Busca ofertas de empleo en portales de El Salvador.
    """
    resultados = []
    query_url = query.lower().replace(" ", "-")
    
    # 1. COMPUTRABAJO
    if "Computrabajo" in fuentes_seleccionadas:
        url = f"https://sv.computrabajo.com/empleos-de-{query_url}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                # Nota: Las clases de Computrabajo cambian. Buscamos estructura genérica de artículos.
                ofertas = soup.find_all('article') 
                
                for oferta in ofertas[:10]: # Limitamos a 10 para no saturar
                    titulo_elem = oferta.find('h2') or oferta.find('a', class_='jobTitle')
                    empresa_elem = oferta.find('a', class_='company') or oferta.find('span', class_='company')
                    ubicacion_elem = oferta.find('span', class_='location') or oferta.find('p')
                    link_elem = oferta.find('a', href=True)
                    
                    if titulo_elem:
                        titulo = titulo_elem.get_text(strip=True)
                        # Filtro de relevancia básico
                        if any(palabra in titulo.lower() for palabra in query.lower().split()):
                            resultados.append({
                                "Puesto": titulo,
                                "Empresa": empresa_elem.get_text(strip=True) if empresa_elem else "No especificado",
                                "Ubicación": ubicacion_elem.get_text(strip=True) if ubicacion_elem else "El Salvador",
                                "Fuente": "Computrabajo",
                                "Salario": "A convenir", # Computrabajo a veces lo oculta en el listado
                                "Fecha": "Reciente",
                                "URL": link_elem['href'] if link_elem else url
                            })
            time.sleep(random.uniform(1.5, 3.0)) # Pausa para no ser baneado
        except Exception as e:
            print(f"Error en Computrabajo: {e}")

    # 2. TECOLOCO
    if "Tecoloco" in fuentes_seleccionadas:
        url = f"https://www.tecoloco.com.sv/empleos-de-{query_url}"
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                ofertas = soup.find_all('div', class_='job-card') or soup.find_all('article')
                
                for oferta in ofertas[:10]:
                    titulo_elem = oferta.find('h2') or oferta.find('h3')
                    empresa_elem = oferta.find('span', class_='company-name')
                    link_elem = oferta.find('a', href=True)
                    
                    if titulo_elem:
                        titulo = titulo_elem.get_text(strip=True)
                        if any(palabra in titulo.lower() for palabra in query.lower().split()):
                            resultados.append({
                                "Puesto": titulo,
                                "Empresa": empresa_elem.get_text(strip=True) if empresa_elem else "No especificado",
                                "Ubicación": "El Salvador",
                                "Fuente": "Tecoloco",
                                "Salario": "No publicado",
                                "Fecha": "Reciente",
                                "URL": f"https://www.tecoloco.com.sv{link_elem['href']}" if link_elem else url
                            })
            time.sleep(random.uniform(1.5, 3.0))
        except Exception as e:
            print(f"Error en Tecoloco: {e}")

    return resultados

def buscar_precios_farmacia(producto):
    """
    Busca precios de medicamentos. 
    NOTA: Las farmacias suelen bloquear scraping directo. 
    Esta es una estructura base que debes ajustar con los selectores reales del sitio.
    """
    resultados = []
    producto_url = producto.lower().replace(" ", "+")
    
    # Ejemplo con una farmacia genérica (Debes poner la URL real y sus selectores)
    url = f"https://www.farmaciseconomicas.com.sv/buscar?q={producto_url}"
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            productos = soup.find_all('div', class_='product-card') # Ajustar clase real
            
            for prod in productos[:5]:
                nombre = prod.find('h3').get_text(strip=True) if prod.find('h3') else "Desconocido"
                precio_texto = prod.find('span', class_='price').get_text(strip=True) if prod.find('span', class_='price') else "$0.00"
                
                # Limpiar precio (quitar signos de moneda)
                precio = re.sub(r'[^\d.]', '', precio_texto)
                
                resultados.append({
                    "Producto": nombre,
                    "Farmacia": "Farmacias Económicas",
                    "Precio": f"${precio}",
                    "Fecha": time.strftime("%Y-%m-%d")
                })
    except Exception as e:
        print(f"Error buscando precios: {e}")
        
    return resultados