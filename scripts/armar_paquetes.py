"""Arma los paquetes por mes que bajan las apps (v1/mes-MM.json) desde los datos de Wikipedia.

Cada paquete trae, para cada día del mes:
- "un-dia-como-hoy": hasta 40 hechos de esa fecha, con su año y enlace.
- "tambien-hoy": nacimientos, santoral y feriados del mundo, para no depender de Wikipedia en vivo.

Uso: python3 scripts/armar_paquetes.py <carpeta con wikipedia-es-MM.json>
Contenido de Wikipedia: licencia CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es).
"""
import datetime
import json
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "v1"
MAX_TEXTO, HECHOS_POR_DIA, NACIMIENTOS_POR_DIA, SANTOS_POR_DIA, FERIADOS_POR_DIA = 140, 40, 15, 6, 8

CERCANOS = [
    "Bolivia", "boliviano", "La Paz", "Sucre", "Cochabamba", "Potosí", "Santa Cruz", "Oruro", "Tarija", "Beni",
    "Pando", "Titicaca", "Argentina", "Chile", "Perú", "Paraguay", "Uruguay", "Brasil", "Colombia", "Venezuela",
    "Ecuador", "México", "Cuba", "Guatemala", "Honduras", "Nicaragua", "Panamá", "Costa Rica", "El Salvador",
    "Dominicana", "Puerto Rico", "Bolívar", "Sudamérica", "Latinoamérica", "inca",
]
PAISES_CERCANOS = [
    "Bolivia", "Argentina", "Brasil", "Chile", "Colombia", "Costa Rica", "Cuba", "Ecuador", "El Salvador",
    "Guatemala", "Honduras", "México", "Nicaragua", "Panamá", "Paraguay", "Perú", "Puerto Rico",
    "República Dominicana", "Uruguay", "Venezuela", "España",
]
ES_SANTO = re.compile(r"^(San|Santo|Santa|Santos|Santas|Beato|Beata|Beatos|Beatas)\s")


def enlace(e, saltar_anexos=True):
    texto = (e.get("texto") or "").lower()
    paginas = [p for p in e.get("paginas", []) if p.get("url") and not (saltar_anexos and (p.get("titulo") or "").startswith("Anexo:"))]
    for p in paginas:
        titulo = re.sub(r"\s*\(.*\)$", "", p.get("titulo") or "").lower()
        if titulo and titulo in texto:
            return p["url"]
    return paginas[0]["url"] if paginas else None


def limpio(texto):
    return re.sub(r"\s*\(en la imagen\)", "", texto or "").strip()


def solo_titulo(texto):
    m = re.match(r"^(.+?)\.(?=[A-ZÁÉÍÓÚÑ¿¡])", texto.strip())
    return (m.group(1) if m else texto).strip()


def nombre_pais(cabecera):
    c = cabecera.strip().rstrip(":").strip()
    for k in range(len(c) // 2, 0, -1):
        candidato = c[-k:]
        if not candidato.startswith(" ") and c[:-k].strip().endswith(candidato):
            return candidato
    return c


def cercania(e):
    return 0 if any(k in (e.get("texto") or "") for k in CERCANOS) else 1


def dia_a_paquete(dia):
    fecha = dia["fecha"]
    candidatos = [e for e in dia["destacados"] + dia["hechos"] if isinstance(e.get("anio"), int) and e.get("texto") and len(limpio(e["texto"])) <= MAX_TEXTO]
    candidatos.sort(key=lambda e: (e not in dia["destacados"], cercania(e), -len(e.get("paginas", []))))
    vistos, hechos = set(), []
    for e in candidatos:
        t = limpio(e["texto"])
        if t.lower() in vistos:
            continue
        vistos.add(t.lower())
        m = {"fecha": fecha, "id": f"w-{fecha}-{len(hechos) + 1}", "anio": e["anio"], "texto": t}
        url = enlace(e)
        if url:
            m["url"] = url
        hechos.append(m)
        if len(hechos) >= HECHOS_POR_DIA:
            break

    nacimientos = [
        {"anio": e["anio"], "texto": limpio(e["texto"]), **({"url": enlace(e, False)} if enlace(e, False) else {})}
        for e in dia["nacimientos"]
        if isinstance(e.get("anio"), int) and e.get("texto")
    ]
    nacimientos.sort(key=lambda n: cercania(n))
    santos, feriados = [], []
    for h in dia["feriados"]:
        t = h.get("texto") or ""
        if "\n" in t:
            cabecera, cuerpo = t.split("\n", 1)
            nombre = solo_titulo(cuerpo)
            if nombre:
                feriados.append({"pais": nombre_pais(cabecera), "nombre": nombre, **({"url": enlace(h, False)} if enlace(h, False) else {})})
        elif ES_SANTO.match(t.strip()):
            santos.append({"nombre": solo_titulo(t), **({"url": enlace(h, False)} if enlace(h, False) else {})})
        elif t.strip():
            feriados.append({"pais": "Mundial", "nombre": solo_titulo(t), **({"url": enlace(h, False)} if enlace(h, False) else {})})

    def peso(f):
        return PAISES_CERCANOS.index(f["pais"]) if f["pais"] in PAISES_CERCANOS else (100 if f["pais"] == "Mundial" else 200)

    feriados.sort(key=peso)
    return hechos, {
        "nacimientos": nacimientos[:NACIMIENTOS_POR_DIA],
        "santos": santos[:SANTOS_POR_DIA],
        "feriados": feriados[:FERIADOS_POR_DIA],
    }


def main(carpeta: pathlib.Path):
    SALIDA.mkdir(exist_ok=True)
    hoy = datetime.date.today().isoformat()
    for ruta in sorted(carpeta.glob("wikipedia-es-*.json")):
        mes = ruta.stem[-2:]
        hechos_mes, tambien = [], {}
        for dia in json.loads(ruta.read_text(encoding="utf-8")):
            hechos, extra = dia_a_paquete(dia)
            hechos_mes += hechos
            tambien[dia["fecha"]] = extra
        paquete = {
            "version": 1,
            "mes": mes,
            "generado": hoy,
            "fuente": "Wikipedia en español, CC BY-SA 4.0",
            "categorias": {"un-dia-como-hoy": hechos_mes},
            "tambien-hoy": tambien,
        }
        (SALIDA / f"mes-{mes}.json").write_text(json.dumps(paquete, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"mes {mes}: {len(hechos_mes)} hechos, {len(tambien)} días")
    meses = sorted(p.stem[-2:] for p in SALIDA.glob("mes-*.json"))
    indice = {
        "version": 1,
        "actualizado": hoy,
        "meses": {m: f"v1/mes-{m}.json" for m in meses},
        "licencias": {"un-dia-como-hoy": "Wikipedia, CC BY-SA 4.0", "tambien-hoy": "Wikipedia, CC BY-SA 4.0"},
    }
    (SALIDA / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
