import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, unquote

import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup

try:
    from ddgs import DDGS
except ImportError:
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        DDGS = None

st.set_page_config(page_title="AgenteSV", page_icon="💼", layout="wide")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-SV,es;q=0.9,en;q=0.8",
}

PORTALES = {
    "Computrabajo": {
        "url": lambda q: f"https://sv.computrabajo.com/trabajo-de-{quote_plus(q.strip().lower().replace(' ', '-'))}",
        "dominio": "sv.computrabajo.com",
        "base": "https://sv.computrabajo.com",
        "cards": "article.box_offer",
        "titulo": "h2 a.js-o-link, h2 a",
        "empresa": "p.fs16 a, p.fs16",
        "ubicacion": "p.fs16 span.mr10",
    },
    "Tecoloco": {
        "url": lambda q: f"https://www.tecoloco.com.sv/empleos?Keywords={quote_plus(q)}",
        "dominio": "tecoloco.com.sv",
        "base": "https://www.tecoloco.com.sv",
        "cards": "div.job-result, tr.job-row, div.oferta, article",
        "titulo": "h2 a, a.job-title, td.title a",
        "empresa": "span.company, div.company, td.company",
        "ubicacion": "span.location, div.location, td.location",
    },
    "BuscoJobs": {
        "url": lambda q: f"https://www.buscojobs.com.sv/ofertas-de-trabajo-de-{quote_plus(q.strip().lower().replace(' ', '-'))}",
        "dominio": "buscojobs.com.sv",
        "base": "https://www.buscojobs.com.sv",
        "cards": "div.ListadoOfertas_oferta__item, article, div[class*='oferta']",
        "titulo": "h2 a, h3 a, a[class*='titulo']",
        "empresa": "span[class*='empresa'], div[class*='empresa']",
        "ubicacion": "span[class*='ubicacion'], div[class*='lugar']",
    },
    "Jooble SV": {
        "url": lambda q: f"https://sv.jooble.org/SearchResult?ukw={quote_plus(q)}",
        "dominio": "sv.jooble.org",
        "base": "https://sv.jooble.org",
        "cards": "article, div[data-test-name='_jobCard']",
        "titulo": "h2 a, a[class*='title']",
        "empresa": "p[class*='company'], div[class*='company']",
        "ubicacion": "div[class*='location'], span[class*='location']",
    },
}

PALABRAS_BASURA = (
    "qué es",
    "que es",
    "curso",
    "funciones",
    "colombia",
    "sena",
    "tecnología en",
    "salario",
    "cómo ser",
    "/blog",
    "trabajos, empleos en tecoloco",
)

_BUSQUEDA_LOCK = threading.Lock()
_ULTIMA_CONSULTA = 0.0


def _limpiar_enlace_ddg(href: str) -> str:
    if "uddg=" in href:
        parte = href.split("uddg=", 1)[1].split("&", 1)[0]
        return unquote(parte)
    return href


def _es_resultado_valido(titulo: str, enlace: str, dominio: str) -> bool:
    enlace_low = (enlace or "").lower()
    titulo_low = (titulo or "").lower()
    if not enlace_low.startswith("http"):
        return False
    if dominio not in enlace_low and (dominio == "sv.jooble.org" and "jooble.org" not in enlace_low):
        return False
    if any(p in titulo_low or p in enlace_low for p in PALABRAS_BASURA):
        return False
    return len(titulo.strip()) >= 6


def _buscar_ddg_html(query: str, dominio: str, nombre: str) -> list[dict]:
    filas = []
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query, "kl": "es-es"},
            headers=HEADERS,
            timeout=12,
        )
        if resp.status_code != 200:
            return filas
        soup = BeautifulSoup(resp.text, "html.parser")
        for res in soup.select("div.result")[:12]:
            a = res.select_one("a.result__a")
            if not a:
                continue
            titulo = a.get_text(" ", strip=True).split("|")[0].split(" - ")[0].strip()
            enlace = _limpiar_enlace_ddg(a.get("href", ""))
            if not _es_resultado_valido(titulo, enlace, dominio):
                continue
            filas.append(
                {
                    "Puesto": titulo,
                    "Empresa": f"Ver en {nombre}",
                    "Ubicación": "El Salvador",
                    "Fuente": nombre,
                    "Método": "Respaldo HTML",
                    "Enlace": enlace,
                }
            )
            if len(filas) >= 6:
                break
    except Exception:
        pass
    return filas


def respaldo_web(puesto: str, dominio: str, nombre: str) -> list[dict]:
    global _ULTIMA_CONSULTA
    filas = []
    query = f"site:{dominio} {puesto}"

    with _BUSQUEDA_LOCK:
        espera = 1.2 - (time.time() - _ULTIMA_CONSULTA)
        if espera > 0:
            time.sleep(espera)
        _ULTIMA_CONSULTA = time.time()

        if DDGS is not None:
            try:
                with DDGS() as ddgs:
                    for r in ddgs.text(query, max_results=10):
                        enlace = r.get("href", "")
                        titulo = (
                            r.get("title", "")
                            .split("|")[0]
                            .split(" - ")[0]
                            .strip()
                        )
                        if not _es_resultado_valido(titulo, enlace, dominio):
                            continue
                        filas.append(
                            {
                                "Puesto": titulo,
                                "Empresa": f"Ver en {nombre}",
                                "Ubicación": "El Salvador",
                                "Fuente": nombre,
                                "Método": "Respaldo DDGS",
                                "Enlace": enlace,
                            }
                        )
                        if len(filas) >= 6:
                            break
            except Exception:
                pass

        if not filas:
            filas = _buscar_ddg_html(query, dominio, nombre)

    return filas


def raspar_portal(nombre: str, puesto: str) -> tuple[str, list[dict]]:
    cfg = PORTALES[nombre]
    resultados = []
    metodo = "Directo"

    try:
        resp = requests.get(cfg["url"](puesto), headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            for item in soup.select(cfg["cards"])[:10]:
                t_el = item.select_one(cfg["titulo"])
                if not t_el or not t_el.get("href"):
                    continue
                e_el = item.select_one(cfg["empresa"])
                u_el = item.select_one(cfg["ubicacion"])
                href = t_el["href"].strip()
                link = href if href.startswith("http") else f"{cfg['base']}{href}"
                titulo = t_el.get_text(" ", strip=True)
                if len(titulo) < 4:
                    continue
                resultados.append(
                    {
                        "Puesto": titulo,
                        "Empresa": e_el.get_text(" ", strip=True) if e_el else "Confidencial",
                        "Ubicación": u_el.get_text(" ", strip=True) if u_el else "El Salvador",
                        "Fuente": nombre,
                        "Método": "Directo",
                        "Enlace": link,
                    }
                )
    except Exception:
        pass

    if not resultados:
        resultados = respaldo_web(puesto, cfg["dominio"], nombre)
        metodo = resultados[0]["Método"] if resultados else "Sin resultados"

    return f"{nombre}: {len(resultados)} ({metodo})", resultados


@st.cache_data(ttl=900, show_spinner=False)
def buscar_en_paralelo(puesto: str, fuentes: tuple[str, ...]) -> tuple[pd.DataFrame, list[str]]:
    filas = []
    estado = []

    with ThreadPoolExecutor(max_workers=max(1, len(fuentes))) as pool:
        futuros = {pool.submit(raspar_portal, f, puesto): f for f in fuentes}
        for fut in as_completed(futuros):
            try:
                resumen, datos = fut.result()
                estado.append(resumen)
                filas.extend(datos)
            except Exception as e:
                estado.append(f"{futuros[fut]}: error ({e})")

    if not filas:
        return pd.DataFrame(), estado

    df = pd.DataFrame(filas).drop_duplicates(subset=["Enlace"])
    return df, estado


with st.sidebar:
    st.header("⚙️ Configuración")
    fuentes = st.multiselect(
        "Fuentes a rastrear",
        options=list(PORTALES.keys()),
        default=list(PORTALES.keys()),
    )
    if st.button("🧹 Limpiar caché", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.markdown(
    """
    <div style='background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%); padding: 2rem; border-radius: 12px; text-align: center; color: white; margin-bottom: 1.5rem;'>
        <h1 style='margin:0;'>🤖 AgenteSV</h1>
        <p style='margin:0.5rem 0 0 0; opacity: 0.9;'>Inteligencia Artificial para el mercado laboral salvadoreño</p>
    </div>
    """,
    unsafe_allow_html=True,
)

puesto_buscado = st.text_input("¿Qué puesto buscas?", placeholder="Ej: Regente de farmacia, Cajero...")

if st.button("🚀 INICIAR BÚSQUEDA", use_container_width=True, type="primary"):
    if not puesto_buscado.strip():
        st.warning("Escribe un puesto antes de buscar.")
    elif not fuentes:
        st.warning("Selecciona al menos una fuente en la barra lateral.")
    else:
        with st.spinner("Consultando fuentes..."):
            df, estado = buscar_en_paralelo(puesto_buscado.strip(), tuple(fuentes))

        st.caption(" | ".join(sorted(estado)))

        if df.empty:
            st.info("No se obtuvieron vacantes. Prueba con un término más corto (por ejemplo, 'Farmacia' o 'Regente').")
        else:
            st.success(f"Se encontraron **{len(df)}** resultados.")
            st.dataframe(
                df,
                column_config={
                    "Enlace": st.column_config.LinkColumn("Postularse", display_text="Ver oferta 🔗")
                },
                use_container_width=True,
                hide_index=True,
            )
