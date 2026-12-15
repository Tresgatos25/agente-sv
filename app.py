import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup

st.set_page_config(page_title="AgenteSV", page_icon="💼", layout="wide")

RUTA_EXTERNAS = Path("data/vacantes_externas.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-SV,es;q=0.9,en;q=0.8",
}

ENLACES_BUSQUEDA = {
    "Tecoloco": lambda q: f"https://www.tecoloco.com.sv/empleos?Keywords={quote_plus(q)}",
    "BuscoJobs": lambda q: f"https://www.buscojobs.com.sv/ofertas-de-trabajo-de-{quote_plus(q.strip().lower().replace(' ', '-'))}",
    "Jooble SV": lambda q: f"https://sv.jooble.org/SearchResult?ukw={quote_plus(q)}",
}


def buscar_computrabajo(puesto: str) -> list[dict]:
    slug = quote_plus(puesto.strip().lower().replace(" ", "-"))
    url = f"https://sv.computrabajo.com/trabajo-de-{slug}"
    resultados = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code != 200:
            return resultados
        soup = BeautifulSoup(resp.text, "html.parser")
        for item in soup.select("article.box_offer")[:12]:
            t_el = item.select_one("h2 a.js-o-link, h2 a")
            if not t_el or not t_el.get("href"):
                continue
            e_el = item.select_one("p.fs16 a, p.fs16")
            u_el = item.select_one("p.fs16 span.mr10")
            href = t_el["href"].strip()
            link = href if href.startswith("http") else f"https://sv.computrabajo.com{href}"
            titulo = re.sub(r"\s+", " ", t_el.get_text(" ", strip=True)).strip()
            if len(titulo) < 4:
                continue
            resultados.append({
                "Puesto": titulo,
                "Empresa": re.sub(r"\s+", " ", e_el.get_text(" ", strip=True)).strip() if e_el else "Confidencial",
                "Ubicación": re.sub(r"\s+", " ", u_el.get_text(" ", strip=True)).strip() if u_el else "El Salvador",
                "Fuente": "Computrabajo",
                "Método": "Directo",
                "Enlace": link,
            })
    except Exception:
        pass
    return resultados


def cargar_externas(puesto: str, fuentes_activas: tuple[str, ...]) -> tuple[list[dict], str | None, dict]:
    if not RUTA_EXTERNAS.exists():
        return [], None, {}
    try:
        data = json.loads(RUTA_EXTERNAS.read_text(encoding="utf-8"))
    except Exception:
        return [], None, {}

    actualizado = data.get("actualizado_en")
    portales = data.get("portales", {})
    tokens = [t for t in re.findall(r"[a-záéíóúñ]{3,}", puesto.lower())]
    filas = []

    for nombre, info in portales.items():
        if nombre not in fuentes_activas:
            continue
        for oferta in info.get("ofertas", []):
            texto = f"{oferta.get('Puesto', '')} {oferta.get('Empresa', '')}".lower()
            if not tokens or any(t in texto for t in tokens):
                filas.append({
                    "Puesto": oferta.get("Puesto", ""),
                    "Empresa": oferta.get("Empresa", f"Ver en {nombre}"),
                    "Ubicación": oferta.get("Ubicación", "El Salvador"),
                    "Fuente": nombre,
                    "Método": oferta.get("Método", "Action JSON"),
                    "Enlace": oferta.get("Enlace", ""),
                })

    return filas, actualizado, portales


@st.cache_data(ttl=900, show_spinner=False)
def buscar_todo(puesto: str, fuentes: tuple[str, ...]) -> tuple[pd.DataFrame, str, str | None, dict]:
    filas = []
    estado_ct = "Computrabajo: 0"

    if "Computrabajo" in fuentes:
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(buscar_computrabajo, puesto)
            for f in as_completed([fut]):
                ct = f.result()
                filas.extend(ct)
                estado_ct = f"Computrabajo: {len(ct)} (Directo)"

    externas, actualizado, estados_portales = cargar_externas(puesto, fuentes)
    filas.extend(externas)

    if not filas:
        return pd.DataFrame(), estado_ct, actualizado, estados_portales

    df = pd.DataFrame(filas)
    df["_clave"] = df["Enlace"].fillna("").str.strip().str.rstrip("/").str.lower()
    df = df.drop_duplicates(subset=["_clave"]).drop(columns=["_clave"]).reset_index(drop=True)
    return df, estado_ct, actualizado, estados_portales


with st.sidebar:
    st.header("⚙️ Configuración")
    fuentes = st.multiselect(
        "Fuentes a rastrear",
        options=["Computrabajo", "Tecoloco", "BuscoJobs", "Jooble SV"],
        default=["Computrabajo", "Tecoloco", "BuscoJobs", "Jooble SV"],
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
        termino = puesto_buscado.strip()
        with st.spinner("Consultando fuentes..."):
            df, estado_ct, actualizado, estados_portales = buscar_todo(termino, tuple(fuentes))

        resumen_ext = [
            f"{p}: {estados_portales.get(p, {}).get('estado', 'sin_json')}"
            for p in fuentes
            if p != "Computrabajo"
        ]
        st.caption(" | ".join([estado_ct] + resumen_ext))
        if actualizado:
            st.caption(f"Última actualización externa (Action): {actualizado}")

        if df.empty:
            st.info("No se obtuvieron vacantes en tabla para este término. Usa los accesos directos de abajo.")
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

        externas_sel = [p for p in fuentes if p in ENLACES_BUSQUEDA]
        if externas_sel:
            st.subheader("🔗 Buscar directo en portales externos")
            cols = st.columns(len(externas_sel))
            for col, portal in zip(cols, externas_sel):
                url = ENLACES_BUSQUEDA[portal](termino)
                col.link_button(f"Abrir {portal}", url, use_container_width=True)
