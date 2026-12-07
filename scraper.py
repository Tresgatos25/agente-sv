import requests
from bs4 import BeautifulSoup
import time
import re

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def limpiar_texto(texto):
    """Elimina basura como 'Postulado', 'Vista', saltos de línea"""
    if not texto:
        return ""
    # Elimina palabras molestas comunes en portales de empleo
    texto = re.sub(r'Postulado|Vista|Aplicar|Ver oferta', '', texto, flags=re.IGNORECASE)
    return texto.strip()

def buscar_empleo(query, fuentes):
    resultados = []
    query_url = query.lower().replace(" ", "-")
    
    # --- 1. COMPUTRABAJO ---
    if "Computrabajo" in fuentes:
        try:
            url = f"https://sv.computrabajo.com/empleos-de-{query_url}"
            response = requests.get(url, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                ofertas = soup.find_all('article') 
                
                for oferta in ofertas[:5]:
                    titulo_elem = oferta.find('h2')
                    empresa_elem = oferta.find('span', class_='company') or oferta.find('a', class_='company')
                    
                    if titulo_elem:
                        titulo_raw = titulo_elem.get_text()
                        empresa_raw = empresa_elem.get_text() if empresa_elem else "No especificado"
                        
                        resultados.append({
                            "Puesto": limpiar_texto(titulo_raw),
                            "Empresa": limpiar_texto(empresa_raw),
                            "Ubicación": "El Salvador",
                            "Fuente": "Computrabajo",
                            "Salario": "A convenir",
                            "Fecha": "Hoy",
                            "URL": url
                        })
            time.sleep(1)
        except Exception as e:
            print(f"Error Computrabajo: {e}")

    # --- 2. TECOLOCO ---
    if "Tecoloco" in fuentes:
        try:
            # Tecoloco usa una estructura diferente
            url = f"https://www.tecoloco.com.sv/empleos-de-{query_url}"
            response = requests.get(url, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                # Tecoloco suele usar divs con clase job-card o similar
                ofertas = soup.find_all('div', class_='job-card') or soup.find_all('article')
                
                for oferta in ofertas[:5]:
                    titulo_elem = oferta.find('h2') or oferta.find('h3')
                    empresa_elem = oferta.find('span', class_='company-name') or oferta.find('div', class_='company')
                    
                    if titulo_elem:
                        resultados.append({
                            "Puesto": limpiar_texto(titulo_elem.get_text()),
                            "Empresa": limpiar_texto(empresa_elem.get_text() if empresa_elem else "No especificado"),
                            "Ubicación": "El Salvador",
                            "Fuente": "Tecoloco",
                            "Salario": "No publicado",
                            "Fecha": "Reciente",
                            "URL": url
                        })
            time.sleep(1)
        except Exception as e:
            print(f"Error Tecoloco: {e}")

    # --- 3. EMPLEOS.GOB.SV (Gobierno) ---
    if "Empleos.gob.sv" in fuentes:
        try:
            # Este portal a veces requiere búsqueda por API o formulario, 
            # pero intentaremos la URL directa de búsqueda si existe
            url = f"https://www.empleos.gob.sv/busqueda?q={query.replace(' ', '+')}"
            response = requests.get(url, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                # Ajustar selectores según la estructura real del sitio
                ofertas = soup.find_all('div', class_='vacante') or soup.find_all('article')
                
                for oferta in ofertas[:5]:
                    titulo_elem = oferta.find('h3') or oferta.find('a')
                    inst_elem = oferta.find('span', class_='institucion') 
                    
                    if titulo_elem:
                        resultados.append({
                            "Puesto": limpiar_texto(titulo_elem.get_text()),
                            "Empresa": limpiar_texto(inst_elem.get_text() if inst_elem else "Institución Pública"),
                            "Ubicación": "El Salvador",
                            "Fuente": "Empleos.gob.sv",
                            "Salario": "Según ley",
                            "Fecha": "Hoy",
                            "URL": url
                        })
            time.sleep(1)
        except Exception as e:
            print(f"Error Empleos.gob.sv: {e}")

    return resultados
