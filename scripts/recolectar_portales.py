import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, urlparse

import requests
from bs4 import BeautifulSoup

SALIDA = Path("data/vacantes_externas.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-SV,es;q=0.9,en;q=0.8",
}

PORTALES = {
    "Tecoloco": {
        "url": lambda q: f"https://www.tecoloco.com.sv/empleos?Keywords={quote_plus(q)}",
        "hosts": ("tecoloco.com.sv", "www.tecoloco.com.sv"),
        "base": "https://www.tecoloco.com.sv",
        "cards": "div.job-result, tr.job-row, div.oferta, article",
        "titulo": "h2 a, a.job-title, td.title a",
        "empresa": "span.company, div.company, td.company",
        "ubicacion": "span.location, div.location, td.location",
    },
    "BuscoJobs": {
        "url": lambda q: f"https://www.buscojobs.com.sv/ofertas-de-trabajo-de-{quote_plus(q)}",
        "hosts": ("buscojobs.com.sv", "www.buscojobs.com.sv"),
        "base": "https://www.buscojobs.com.sv",
        "cards": "div.ListadoOfertas_oferta__item, article, div[class*='oferta']",
        "titulo": "h2 a, h3 a, a[class*='titulo']",
        "empresa": "span[class*='empresa'], div[class*='empresa']",
        "ubicacion": "span[class*='ubicacion'], div[class*='lugar']",
    },
    "Jooble SV": {
        "url": lambda q: f"https://sv.jooble.org/SearchResult?ukw={quote_plus(q)}",
        "hosts": ("sv.jooble.org",),
        "base": "https://sv.jooble.org",
        "cards": "article, div[data-test-name='_jobCard']",
        "titulo": "h2 a, a[class*='title']",
        "empresa": "p[class*='company'], div[class*='company']",
        "ubicacion": "div[class*='location'], span[class*='location']",
    },
}

BLOQUEOS = (
    "captcha", "realgm", "nba", "knicks", "nets", "reddit.com",
    "colombia", "sena", "qué es", "que es", "/blog",
)


def host_valido(enlace: str, hosts: tuple[str, ...]) -> bool:
    try:
        host = (urlparse(enlace).netloc or "").lower().removeprefix("www.")
        return any(host == h.removeprefix("www.") for h in hosts)
    except Exception:
        return False


def raspar_directo(nombre: str, cfg: dict, termino: str) -> list[dict]:
    ofertas = []
    try:
        r = requests.get(cfg["url"](termino), headers=HEADERS, timeout=12)
        if r.status_code != 200:
            return ofertas
        soup = BeautifulSoup(r.text, "html.parser")
        for card in soup.select(cfg["cards"])[:12]:
            t_el = card.select_one(cfg["titulo"])
            if not t_el or not t_el.get("href"):
                continue
            href = t_el["href"].strip()
            enlace = href if href.startswith("http") else f"{cfg['base']}{href}"
            if not host_valido(enlace, cfg["hosts"]):
                continue
            titulo = re.sub(r"\s+", " ", t_el.get_text(" ", strip=True)).strip()
            if len(titulo) < 5 or any(b in titulo.lower() or b in enlace.lower() for b in BLOQUEOS):
                continue
            e_el = card.select_one(cfg["empresa"])
            u_el = card.select_one(cfg["ubicacion"])
            ofertas.append({
                "Puesto": titulo,
                "Empresa": re.sub(r"\s+", " ", e_el.get_text(" ", strip=True)).strip() if e_el else "Confidencial",
                "Ubicación": re.sub(r"\s+", " ", u_el.get_text(" ", strip=True)).strip() if u_el else "El Salvador",
                "Fuente": nombre,
                "Método": "Directo (Action)",
                "Enlace": enlace,
                "Consulta": termino,
            })
    except Exception:
        pass
    return ofertas


def buscar_serper(nombre: str, dominio: str, hosts: tuple[str, ...], termino: str, api_key: str) -> list[dict]:
    ofertas = []
    try:
        r = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": f"site:{dominio} {termino}", "gl": "sv", "hl": "es", "num": 8},
            timeout=12,
        )
        if r.status_code != 200:
            return ofertas
        for item in r.json().get("organic", []):
            enlace = item.get("link", "")
            titulo = (item.get("title", "") or "").split("|")[0].split(" - ")[0].strip()
            if not host_valido(enlace, hosts) or len(titulo) < 5:
                continue
            if any(b in titulo.lower() or b in enlace.lower() for b in BLOQUEOS):
                continue
            ofertas.append({
                "Puesto": titulo,
                "Empresa": f"Ver en {nombre}",
                "Ubicación": "El Salvador",
                "Fuente": nombre,
                "Método": "Serper (Action)",
                "Enlace": enlace,
                "Consulta": termino,
            })
    except Exception:
        pass
    return ofertas


def main() -> None:
    api_key = os.getenv("SERPER_API_KEY", "").strip()
    terminos = ("farmacia", "regente")
    payload = {
        "actualizado_en": datetime.now(timezone.utc).isoformat(),
        "portales": {},
    }

    for nombre, cfg in PORTALES.items():
        acumuladas = []
        for termino in terminos:
            acumuladas.extend(raspar_directo(nombre, cfg, termino))
        metodo_usado = "directo"

        if not acumuladas and api_key:
            for termino in terminos:
                acumuladas.extend(buscar_serper(nombre, cfg["hosts"][0], cfg["hosts"], termino, api_key))
            metodo_usado = "serper"

        vistas = set()
        limpias = []
        for o in acumuladas:
            clave = o["Enlace"].rstrip("/").lower()
            if clave not in vistas:
                vistas.add(clave)
                limpias.append(o)

        payload["portales"][nombre] = {
            "estado": "ok" if limpias else "sin_acceso",
            "metodo": metodo_usado if limpias else "enlace_directo",
            "ofertas": limpias[:20],
        }

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
