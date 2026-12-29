"""Calcula las métricas de PROTOCOLO.md desde resultados/respuestas.jsonl."""
from __future__ import annotations

import json
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RES = AQUI / "resultados"
RAIZ = AQUI.parents[1]  # raíz del repositorio
CORPUS = RAIZ / "data" / "meddocan" / "corpus" / "test" / "brat"
sys.path.insert(0, str(RAIZ))
from src import anonymizer as an  # noqa: E402

CAMPOS = {  # campo -> (inicio de línea, etiqueta de la anotación de referencia)
    "nombre": (r"Nombre", "NOMBRE_SUJETO_ASISTENCIA"),
    "apellidos": (r"Apellidos", "NOMBRE_SUJETO_ASISTENCIA"),
    "numero_historia": (r"NHC", "ID_SUJETO_ASISTENCIA"),
    "fecha_nacimiento": (r"Fecha de nacimiento", "FECHAS"),
    "fecha_ingreso": (r"Fecha de Ingreso", "FECHAS"),
    "medico": (r"M[ée]dico", "NOMBRE_PERSONAL_SANITARIO"),
    "edad": (r"Edad", "EDAD_SUJETO_ASISTENCIA"),
    "localidad": (r"Localidad", "TERRITORIO"),
}
_TAGS = "|".join(sorted({re.escape(a) for v in an._TAG_ALIASES.values() for a in v},
                        key=len, reverse=True))
# Restos de placeholder tras restaurar: [TAG_n], TAG_n, [TAG], [OTRA_3]…
RESTO = re.compile(rf"\[\s*[^\W\d_][^\[\]\n]{{0,30}}?[\s_]*\d+\s*\]|\[\s*(?:{_TAGS})[^\[\]\n]{{0,25}}\]"
                   rf"|(?<![\w\[])(?:{_TAGS})_\d+\]?")
EXACTO = re.compile(r"\[[A-Z]+_\d+\]")
VACIAS = set("""para como este esta estos estas pero sobre entre desde hasta donde cuando tras
ante bajo según sin con los las una unos unas del por que más muy fue ser sus paciente caso
clínico médico responsable fecha ingreso años edad presenta presentó presentaba realizó
realizó mediante tiene tenía también durante posteriormente siendo""".split())


def norma(t) -> str:
    t = unicodedata.normalize("NFD", str(t).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", t))


def anotaciones(doc: str) -> list:
    out = []
    for linea in (CORPUS / f"{doc}.ann").read_text(encoding="utf-8").splitlines():
        p = linea.split("\t")
        if linea.startswith("T") and len(p) >= 3:
            cab = p[1].split()
            out.append((cab[0], int(cab[1]), int(cab[-1]), p[2]))
    return sorted(out, key=lambda x: x[1])


def verdad(doc: str) -> dict:
    """Valor de referencia de cada campo, tomado de las anotaciones de MEDDOCAN."""
    texto = (CORPUS / f"{doc}.txt").read_text(encoding="utf-8")
    anot, out = anotaciones(doc), {}
    for campo, (ini, etiqueta) in CAMPOS.items():
        m = re.search(rf"^\s*{ini}[^:\n]*:.*$", texto, re.M)
        if m:
            v = [a[3] for a in anot if a[0] == etiqueta and m.start() <= a[1] < m.end()]
            if v:
                out[campo] = v[0] if campo != "localidad" else " ".join(v)
    return out


def clasificar(valor, ref: str, otras: set) -> str:
    v, r = norma(valor), norma(ref)
    if RESTO.search(str(valor)):
        return "sin_resolver"
    if not v:
        return "vacio"
    v = re.sub(r"^(dr|dra|don|dona)\s+", "", v)
    if v == r or v.replace(" ", "") == r.replace(" ", ""):
        return "correcto"
    if v in otras:
        return "otra_entidad"
    a, b = set(v.split()), set(r.split())
    return "parcial" if a & b and (a <= b or b <= a) else "otro_error"


def placeholders(fila: dict) -> dict:
    """Cuenta qué hizo el modelo con los placeholders en su respuesta en bruto."""
    bruto, mapa = fila["bruto"], fila["mapa"]
    exactos = sum(1 for p in EXACTO.findall(bruto) if p in mapa)
    marca = an._restore_all(bruto, {k: "\ue100" for k in mapa}, None)
    restaurados = marca.count("\ue100")
    restos = RESTO.findall(fila["texto"])
    return {"exactos": exactos, "alterados_restaurados": max(0, restaurados - exactos),
            "sin_resolver": len(restos),
            "inventados": sum(1 for p in restos if EXACTO.fullmatch(p) and p not in mapa),
            "ejemplos": restos[:5]}


def contenido(texto: str, phi: set) -> set:
    return {t for t in norma(RESTO.sub(" ", texto)).split()
            if (len(t) >= 4 or t.isdigit()) and t not in phi and t not in _VAC}


_VAC = {norma(v) for v in VACIAS}


def f1(a: set, b: set) -> float:
    return 2 * len(a & b) / (len(a) + len(b)) if a or b else 1.0


def media_ic(x: list, n=2000) -> list:
    if not x:
        return [None, None, None]
    rng = random.Random(42)
    m = sorted(sum(rng.choices(x, k=len(x))) / len(x) for _ in range(n))
    return [round(v, 4) for v in (sum(x) / len(x), m[int(.025 * n)], m[int(.975 * n) - 1])]


def leer_json(texto: str) -> dict:
    m = re.search(r"\{.*\}", texto, re.S)
    try:  # strict=False admite saltos de línea sin escapar dentro de un valor
        d = json.loads(m.group(0), strict=False) if m else {}
        return {norma(k).replace(" ", "_"): v for k, v in d.items()} if isinstance(d, dict) else {}
    except ValueError:
        return {}


def json_valido(texto: str) -> bool:
    try:
        json.loads(texto)
        return True
    except ValueError:
        return False


def main() -> int:
    ultimas: dict = {}
    intentos_fallidos = 0
    for linea in (RES / "respuestas.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            f = json.loads(linea)
        except ValueError:
            continue
        intentos_fallidos += not f["ok"]
        k = (f["modelo"], f["doc"], f["tarea"], f["brazo"])
        if f["ok"] or k not in ultimas:
            ultimas[k] = f
    entorno = json.loads((RES / "entorno.json").read_text(encoding="utf-8"))
    salida = {"entorno": entorno, "intentos_fallidos": intentos_fallidos, "modelos": {}}
    modelos = list(dict.fromkeys(k[0] for k in ultimas))
    for modelo in modelos:
        filas = {k[1:]: f for k, f in ultimas.items() if k[0] == modelo and f["ok"]}
        r: dict = {"documentos": len({k[1] for k in ultimas if k[0] == modelo}),
                   "llamadas_sin_respuesta": sum(1 for k, f in ultimas.items()
                                                 if k[0] == modelo and not f["ok"]),
                   "respuestas_cortadas": sum(bool(f.get("cortada")) for f in filas.values())}
        # 1. Placeholders
        r["placeholders"] = {}
        for tarea in ("resumen", "extraccion"):
            for brazo in ("pukara", "pukara_aviso"):
                c, docs_mal, n_docs, ej = Counter(), 0, 0, Counter()
                for (_doc, t, b), f in filas.items():
                    if (t, b) == (tarea, brazo):
                        p = placeholders(f)
                        ej.update(p.pop("ejemplos"))
                        c.update(p)
                        n_docs += 1
                        docs_mal += p["sin_resolver"] > 0
                r["placeholders"][f"{tarea}/{brazo}"] = {
                    **{k: c[k] for k in ("exactos", "alterados_restaurados",
                                         "sin_resolver", "inventados")},
                    "respuestas": n_docs, "respuestas_con_restos": docs_mal,
                    "ejemplos": [x for x, _ in ej.most_common(10)]}
        # 2. Extracción
        r["extraccion"], comparables = {}, []
        docs_ext = [d for d in dict.fromkeys(k[0] for k in filas)
                    if all((d, "extraccion", b) in filas
                           for b in ("original_1", "pukara", "pukara_aviso"))]
        detalle = []
        for brazo in ("original_1", "pukara", "pukara_aviso"):
            c, por_campo = Counter(), defaultdict(Counter)
            for d in docs_ext:
                ref = verdad(d)
                todas = {norma(a[3]) for a in anotaciones(d)}
                datos = leer_json(filas[(d, "extraccion", brazo)]["texto"])
                for campo, v in ref.items():
                    val = datos.get(campo, "")
                    val = " ".join(map(str, val)) if isinstance(val, list) else val
                    est = clasificar(val, v, todas - {norma(v)})
                    c[est] += 1
                    por_campo[campo][est] += 1
                    detalle.append({"doc": d, "brazo": brazo, "campo": campo,
                                    "referencia": v, "valor": val, "estado": est})
            tot = sum(c.values())
            propias = [filas[(d, "extraccion", brazo)] for d in docs_ext]
            r["extraccion"][brazo] = {"campos": tot, **dict(c),
                                      "json_invalido": sum(not json_valido(f["texto"]) for f in propias),
                                      "json_invalido_antes_de_restaurar": sum(
                                          not json_valido(f.get("bruto", f["texto"])) for f in propias),
                                      "exactitud": round(c["correcto"] / tot, 4) if tot else None,
                                      "por_campo": {k: dict(v) for k, v in por_campo.items()}}
        por_doc = defaultdict(lambda: defaultdict(list))
        for x in detalle:
            por_doc[x["doc"]][x["brazo"]].append(x["estado"] == "correcto")
        for b in ("pukara", "pukara_aviso"):
            comparables = [sum(v[b]) / len(v[b]) - sum(v["original_1"]) / len(v["original_1"])
                           for v in por_doc.values()]
            r["extraccion"][b]["diferencia_frente_a_original"] = media_ic(comparables)
        # 3. Fidelidad del resumen, frente a la variación propia del modelo
        sims = defaultdict(list)
        numeros = defaultdict(lambda: [0, 0])
        for d in dict.fromkeys(k[0] for k in filas):
            if not all((d, "resumen", b) in filas
                       for b in ("original_1", "original_2", "pukara", "pukara_aviso")):
                continue
            phi = {t for a in anotaciones(d) for t in norma(a[3]).split()}
            fuente = set(norma((CORPUS / f"{d}.txt").read_text(encoding="utf-8")).split())
            c = {b: contenido(filas[(d, "resumen", b)]["texto"], phi)
                 for b in ("original_1", "original_2", "pukara", "pukara_aviso")}
            propio = f1(c["original_1"], c["original_2"])
            sims["original_vs_original"].append(propio)
            for b in ("pukara", "pukara_aviso"):
                s = (f1(c["original_1"], c[b]) + f1(c["original_2"], c[b])) / 2
                sims[f"{b}_vs_original"].append(s)
                sims[f"diferencia_{b}"].append(s - propio)
            for b, s in c.items():
                nums = {t for t in s if t.isdigit()}
                numeros[b][0] += len(nums - fuente)
                numeros[b][1] += len(nums)
        r["resumen"] = {"documentos": len(sims["original_vs_original"]),
                        **{k: media_ic(v) for k, v in sims.items()},
                        "numeros_que_no_estan_en_el_texto": {
                            k: {"n": v[0], "de": v[1]} for k, v in numeros.items()}}
        r["segundos_medianos"] = {}
        for b in ("original_1", "pukara"):
            s = sorted(f["segundos"] for k, f in filas.items() if k[1:] == ("resumen", b))
            r["segundos_medianos"][b] = s[len(s) // 2] if s else None
        salida["modelos"][modelo] = r
        nombre = re.sub(r"[^\w.-]+", "_", modelo)
        (RES / f"extraccion_{nombre}.json").write_text(
            json.dumps(detalle, indent=1, ensure_ascii=False), encoding="utf-8")
    (RES / "resultados.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False),
                                         encoding="utf-8")
    (RES / "INFORME.md").write_text(informe(salida), encoding="utf-8")
    hoja_ciega(ultimas, modelos)
    print(f"Listo: {RES / 'INFORME.md'}")
    return 0


def _pc(x) -> str:
    return "—" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def _ic(v, puntos=False) -> str:
    if v[0] is None:
        return "—"
    s = [f"{100 * x:.1f}".replace(".", ",") for x in v]
    return f"{s[0]}{' puntos' if puntos else ' %'} (IC 95 %: {s[1]} a {s[2]})"


def informe(s: dict) -> str:
    o = ["# Prueba de Pukara con LLM locales", "",
         f"Fecha: {s['entorno']['fecha']}. Ollama {s['entorno']['ollama']}. "
         f"GPU: {s['entorno']['gpu']}.", ""]
    for m, r in s["modelos"].items():
        o += [f"## {m}", "",
              f"{r['documentos']} documentos. Llamadas sin respuesta: {r['llamadas_sin_respuesta']}. "
              f"Respuestas cortadas: {r['respuestas_cortadas']}.", "",
              "### Placeholders en la respuesta del modelo", "",
              "| Tarea / condición | Intactos | Alterados y restaurados | Sin resolver "
              "| De ellos, inventados | Respuestas con restos |", "|---|---|---|---|---|---|"]
        for k, p in r["placeholders"].items():
            o.append(f"| {k} | {p['exactos']} | {p['alterados_restaurados']} | {p['sin_resolver']} "
                     f"| {p['inventados']} | {p['respuestas_con_restos']}/{p['respuestas']} |")
        est = ["correcto", "parcial", "otra_entidad", "sin_resolver", "vacio", "otro_error"]
        o += ["", "### Extracción de datos de la cabecera", "",
              "| Condición | " + " | ".join(e.replace("_", " ") for e in est)
              + " | Exactitud | Diferencia con el original |", "|---" * 9 + "|"]
        for b, e in r["extraccion"].items():
            d = e.get("diferencia_frente_a_original")
            o.append(f"| {b} | " + " | ".join(str(e.get(x, 0)) for x in est)
                     + f" | {_pc(e['exactitud'])} | {_ic(d, True) if d else 'referencia'} |")
        o += ["", "JSON no válido (antes de restaurar → después): " + "; ".join(
            f"{b} {e['json_invalido_antes_de_restaurar']} → {e['json_invalido']}"
            for b, e in r["extraccion"].items()) + "."]
        z = r["resumen"]
        o += ["", f"### Resúmenes ({z['documentos']} documentos)", "",
              "Coincidencia de contenido clínico (sin datos identificativos):", "",
              f"- Dos resúmenes del mismo original: {_ic(z.get('original_vs_original', [None]))}"]
        for b in ("pukara", "pukara_aviso"):
            o += [f"- {b} frente al original: {_ic(z.get(b + '_vs_original', [None]))}; diferencia "
                  f"{_ic(z.get('diferencia_' + b, [None]), True)}"]
        o += ["", "Números del resumen que no aparecen en el texto: "
              + "; ".join(f"{b} {v['n']}/{v['de']}" for b, v in
                          z["numeros_que_no_estan_en_el_texto"].items()) + ".", "",
              f"Tiempo mediano por resumen: {r['segundos_medianos']['original_1']} s directo, "
              f"{r['segundos_medianos']['pukara']} s con Pukara.", ""]
    o += ["La coincidencia de palabras no sustituye a la revisión clínica: "
          "rellenad `revision_clinica.xlsx`.", ""]
    return "\n".join(o)


def hoja_ciega(filas: dict, modelos: list, n=20) -> None:
    """Pares de resúmenes en orden aleatorio, sin decir cuál pasó por Pukara."""
    # Una hoja por modelo; la primera conserva su nombre. Nunca se pisa una empezada.
    hechos = set()
    for c in RES.glob("clave_no_abrir_antes_de_revisar*.json"):
        hechos |= {v["modelo"] for v in json.loads(c.read_text(encoding="utf-8")).values()}
    for m in modelos:
        if m not in hechos:
            una_hoja({k: f for k, f in filas.items() if k[0] == m}, [m], n,
                     "" if not hechos else "_" + re.sub(r"[^\w.-]+", "_", m))
            hechos.add(m)


def una_hoja(filas: dict, modelos: list, n: int, sufijo: str) -> None:
    destino = RES / f"revision_clinica{sufijo}.xlsx"
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError:
        return
    if len({k[1] for k in filas}) < 10:
        return  # prueba corta: todavía no hay material para revisar
    rng, clave = random.Random(42), {}
    wb = Workbook()
    ws = wb.active
    ws.title = "Revisión"
    ws.append(["Caso", "Texto original", "Resumen A", "Resumen B", "A: ¿omite algo importante?",
               "A: ¿contiene un error?", "B: ¿omite algo importante?", "B: ¿contiene un error?",
               "¿Cuál es mejor?", "Comentario"])
    caso = 0
    for m in modelos:
        docs = [k[1] for k, f in filas.items() if k[0] == m and k[2:] == ("resumen", "pukara")
                and f["ok"] and filas.get((m, k[1], "resumen", "original_1"), {}).get("ok")]
        for d in docs[:n // max(1, len(modelos))]:
            caso += 1
            par = ["original_1", "pukara"]
            rng.shuffle(par)
            clave[caso] = {"modelo": m, "doc": d, "A": par[0], "B": par[1]}
            ws.append([caso, (CORPUS / f"{d}.txt").read_text(encoding="utf-8"),
                       *(filas[(m, d, "resumen", b)]["texto"] for b in par)])
    for col, w in zip("ABCDEFGHIJ", (7, 90, 55, 55, 16, 16, 16, 16, 14, 40)):
        ws.column_dimensions[col].width = w
    for fila in ws.iter_rows():
        for c in fila:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[1]:
        c.font = Font(bold=True)
    ws.freeze_panes = "B2"
    if caso:
        for rango, op in ((f"E2:H{caso + 1}", '"Sí,No"'), (f"I2:I{caso + 1}", '"A,B,Igual"')):
            dv = DataValidation(type="list", formula1=op, allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(rango)
    wb.save(destino)
    (RES / f"clave_no_abrir_antes_de_revisar{sufijo}.json").write_text(
        json.dumps(clave, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
