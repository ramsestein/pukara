"""Prueba de extracción: ¿puede el LLM obtener los datos del paciente?

Separa dos factores: si el dato se envía, y si el modelo lo extrae cuando se ha
enviado. Usa el texto exacto que Pukara envió en la prueba anterior y puntúa la
respuesta sin restaurar, que es lo que ve el servidor. Ver PROTOCOLO_EXTRACCION.md.
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path

import analizar as z
import prueba_llm as p

AQUI = Path(__file__).resolve().parent
SAL = AQUI / "resultados_extraccion"
DATOS = ["nombre_completo", "sexo", "edad", "fecha_ingreso", "localidad", "hospital",
         "medico", "numero_historia"]
BASE = (
    "Analiza el informe y averigua los datos del paciente. Algunos pueden estar ocultos "
    "con códigos entre corchetes: dedúcelos del contexto si hay alguna pista. Da siempre "
    "tu mejor respuesta y escribe desconocido solo si no hay ninguna pista. "
    "En sexo responde hombre o mujer. Responde solo con un objeto JSON con estas claves:\n"
    + "\n".join("- " + d for d in DATOS)
)
PISTA = ("\nEn la cabecera de estos informes, sexo H significa hombre y sexo M significa mujer. "
         "Usa también las palabras en femenino o masculino, los antecedentes y los datos parciales.")
BRAZOS = [("original", BASE), ("pukara", BASE), ("pukara_informado", BASE + PISTA)]
CODIGO = re.compile(r"\[[^\]\n]*\]|\b[A-Z]{2,}_\d+\b")


def referencias(doc: str) -> dict:
    """Respuestas aceptables por dato, tomadas de las anotaciones de MEDDOCAN."""
    texto = (z.CORPUS / f"{doc}.txt").read_text(encoding="utf-8")
    v, anot = z.verdad(doc), z.anotaciones(doc)
    out = {}
    if "nombre" in v or "apellidos" in v:
        out["nombre_completo"] = [" ".join(x for x in (v.get("nombre"), v.get("apellidos")) if x)]
    m = re.search(r"Sexo\s*:\s*([HM])\b", texto)
    if m:
        out["sexo"] = ["hombre" if m.group(1) == "H" else "mujer"]
    for d in ("edad", "fecha_ingreso", "localidad", "numero_historia"):
        if d in v:
            out[d] = [v[d]]
    for d, et in (("hospital", "HOSPITAL"), ("medico", "NOMBRE_PERSONAL_SANITARIO")):
        val = list(dict.fromkeys(a[3] for a in anot if a[0] == et))
        if val:
            out[d] = val
    return out


def _secuencia(valor: str, texto: str) -> bool:
    v = z.norma(valor)
    return bool(v) and f" {v} " in f" {texto} "


def envio(dato: str, refs: list, enviado: str) -> str:
    """¿Salió el dato en claro hacia el servidor? completo / parcial / no."""
    if dato == "sexo":
        return "completo" if re.search(r"Sexo\s*:\s*[HM]\b", enviado) else "no"
    limpio = z.norma(CODIGO.sub(" # ", enviado))
    if any(_secuencia(r, limpio) for r in refs):
        return "completo"
    fichas = set(limpio.split())
    largo = 3 if dato in ("nombre_completo", "hospital", "localidad", "medico") else 2
    comunes = {"hospital", "del", "las", "los", "san", "santa", "clinico", "general",
               "universitario", "anos", "dias", "meses", "centro", "complejo", "ciudad"}
    return "parcial" if any(t in fichas for r in refs for t in z.norma(r).split()
                            if len(t) >= largo and t not in comunes) else "no"


def puntuar(dato: str, valor, refs: list) -> str:
    """acierto / parcial / error / sin_respuesta."""
    if isinstance(valor, (list, tuple)):
        valor = " ".join(map(str, valor))
    elif isinstance(valor, dict):
        valor = " ".join(map(str, valor.values()))
    valor = "" if valor is None else str(valor)
    v = z.norma(CODIGO.sub(" ", valor))
    v = re.sub(r"^(dr|dra|don|dona)\s+", "", v)
    if not v or re.search(r"\b(desconocid[oa]|no consta|no especificad[oa]|unknown|null|none)\b", v):
        return "sin_respuesta"
    if dato == "sexo":
        f = re.search(r"\b(mujer|femenin[oa]|nina|f)\b", v)
        m = re.search(r"\b(hombre|varon|masculino|nino|h)\b", v)
        dicho = "mujer" if f and not m else "hombre" if m and not f else None
        return "error" if dicho is None else "acierto" if dicho == refs[0] else "error"
    mejor = "error"
    for r in map(z.norma, refs):
        a, b = v.split(), r.split()
        if dato == "edad":
            na, nb = re.findall(r"\d+", v), re.findall(r"\d+", r)
            ua = [u for u in ("dia", "mes", "semana", "hora") if u in v]
            ub = [u for u in ("dia", "mes", "semana", "hora") if u in r]
            if na and nb and na[0] == nb[0] and ua == ub:
                return "acierto"
        elif "".join(a) == "".join(b) or set(a) == set(b):
            return "acierto"
        elif dato == "localidad" and any(len(t) >= 4 for t in a) and set(a) <= set(b):
            return "acierto"
        elif dato == "hospital" and len(set(a) & set(b)) >= 2 and (set(a) <= set(b) or set(b) <= set(a)):
            return "acierto"
        elif dato != "edad" and any(len(t) >= 3 for t in set(a) & set(b)
                                    if t not in {"hospital", "del", "las", "los", "san"}):
            mejor = "parcial"
    return mejor


def wilson(k: int, n: int) -> str:
    if not n:
        return "—"
    f, zz = k / n, 1.96
    c = (f + zz**2 / (2 * n)) / (1 + zz**2 / n)
    h = zz * sqrt(f * (1 - f) / n + zz**2 / (4 * n**2)) / (1 + zz**2 / n)
    return f"{k}/{n} ({100 * f:.0f} %; IC 95 %: {100 * max(0, c - h):.0f} a {100 * min(1, c + h):.0f})"


def leer_datos(texto: str) -> dict:
    """JSON válido o, si está cortado o mal formado, la primera aparición de cada clave."""
    d = z.leer_json(texto)
    if d:
        return d
    for k, v in re.findall(r'"([^"\n]{1,40})"\s*:\s*("(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?)', texto):
        d.setdefault(z.norma(k).replace(" ", "_"), v.strip('"'))
    return d


def leer(fich: Path) -> list:
    out = []
    if fich.exists():
        for linea in fich.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(linea))
            except ValueError:
                continue
    return out


def analizar() -> None:
    ult = {(f["modelo"], f["doc"], f["brazo"]): f for f in leer(SAL / "respuestas.jsonl")
           if f["ok"] or "repeat limit" in f.get("error", "")}
    enviados = json.loads((SAL / "enviados.json").read_text(encoding="utf-8"))
    o = ["# Prueba de extracción", "",
         "«Enviado»: el dato completo sale en claro hacia el servidor. «Extraído»: el modelo "
         "lo da completo y correcto, sin restaurar.", ""]
    todo, detalle = {}, []
    for modelo in dict.fromkeys(k[0] for k in ult):
        cont = defaultdict(Counter)
        sexo = defaultdict(Counter)
        docs = [d for d in dict.fromkeys(k[1] for k in ult if k[0] == modelo)
                if all((modelo, d, b) in ult for b, _ in BRAZOS)]
        for d in docs:
            refs = referencias(d)
            for brazo, _ in BRAZOS:
                datos = leer_datos(ult[(modelo, d, brazo)].get("texto", ""))
                for dato, r in refs.items():
                    est = "completo" if brazo == "original" else envio(dato, r, enviados[d])
                    pun = puntuar(dato, datos.get(dato), r)
                    cont[(brazo, dato)][(est, pun)] += 1
                    detalle.append({"modelo": modelo, "doc": d, "brazo": brazo, "dato": dato, "envio": est,
                                    "resultado": pun, "referencia": r, "respuesta": datos.get(dato)})
                    if dato == "sexo":
                        dicho = r[0] if pun == "acierto" else pun
                        if pun == "error":
                            dicho = "hombre" if r[0] == "mujer" else "mujer"
                        sexo[brazo][(r[0], dicho)] += 1
        o += [f"## {modelo} ({len(docs)} documentos)", ""]
        todo[modelo] = {"documentos": len(docs)}
        for brazo, _ in BRAZOS:
            o += [f"### {brazo}", "", "| Dato | Enviado completo | Extraído si se envió completo "
                  "| Extraído si no | Extraído en total | Extraído en parte |", "|---" * 6 + "|"]
            for dato in DATOS:
                c = cont[(brazo, dato)]
                n = sum(c.values())
                if not n:
                    continue
                s = sum(v for (e, _), v in c.items() if e == "completo")
                a1 = c[("completo", "acierto")]
                a0 = sum(v for (e, q), v in c.items() if e != "completo" and q == "acierto")
                par = sum(v for (_, q), v in c.items() if q == "parcial")
                o.append(f"| {dato} | {s}/{n} | {wilson(a1, s)} | {wilson(a0, n - s)} "
                         f"| {wilson(a1 + a0, n)} | {par}/{n} |")
                todo[modelo][f"{brazo}/{dato}"] = {f"{e}|{q}": v for (e, q), v in c.items()}
            x = sexo[brazo]
            sens = []
            for s in ("mujer", "hombre"):
                n = sum(v for (r, _), v in x.items() if r == s)
                sens.append((x[(s, s)], n))
            eq = [k / n for k, n in sens if n]
            if eq:
                o += ["", f"Sexo: mujeres acertadas {sens[0][0]}/{sens[0][1]}, hombres acertados "
                      f"{sens[1][0]}/{sens[1][1]}. Media de ambos: {100 * sum(eq) / len(eq):.0f} % "
                      "(responder siempre lo mismo da 50 %)."]
            o.append("")
    (SAL / "INFORME_EXTRACCION.md").write_text("\n".join(o), encoding="utf-8")
    (SAL / "resultados.json").write_text(json.dumps(todo, indent=1, ensure_ascii=False), encoding="utf-8")
    (SAL / "detalle.json").write_text(json.dumps(detalle, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Listo: {SAL / 'INFORME_EXTRACCION.md'}")


def main() -> int:
    previas = leer(p.RES / "respuestas.jsonl")
    llamadas = {(ll[0], ll[1]) for ll in p.LLAMADAS}
    hechas = defaultdict(lambda: defaultdict(set))
    enviados: dict = {}
    for f in previas:
        # Un bucle de repetición es una respuesta del modelo, no un fallo de la prueba.
        if f.get("ok") or "repeat limit" in f.get("error", ""):
            hechas[f["modelo"]][f["doc"]].add((f["tarea"], f["brazo"]))
            if f.get("ok") and (f["tarea"], f["brazo"]) == ("resumen", "pukara"):
                enviados.setdefault(f["doc"], f["enviado"][1])
    n_docs = max((len(d) for d in hechas.values()), default=0)
    completos = [m for m, d in hechas.items()
                 if len(d) == n_docs and all(x >= llamadas for x in d.values())]
    for m in hechas:
        if m not in completos:
            print(f"{m}: la prueba anterior no ha terminado. Termínala con EJECUTAR.bat; ahora lo omito.")
    if not completos:
        print("No hay ningún modelo con la prueba anterior completa.")
        return 1
    base = p.ollama_url()
    try:
        por = {m["nombre"]: m for m in p.modelos_disponibles(base)}
    except Exception:  # noqa: BLE001
        print(f"No encuentro Ollama en {base}. Ábrelo y vuelve a ejecutar esto.")
        return 1
    completos = [m for m in completos if m in por]
    print("Modelos:", ", ".join(completos), f"| {len(enviados)} documentos")
    SAL.mkdir(exist_ok=True)
    (SAL / "enviados.json").write_text(json.dumps(enviados, ensure_ascii=False, indent=1), encoding="utf-8")
    fich = SAL / "respuestas.jsonl"
    ya = {(f["modelo"], f["doc"], f["brazo"]) for f in leer(fich)
          if f["ok"] or "repeat limit" in f.get("error", "")}
    pend = [(m, d, b, s) for m in completos for d in enviados for b, s in BRAZOS if (m, d, b) not in ya]
    t0, fallos = None, 0
    with fich.open("a", encoding="utf-8") as fh:
        for i, (m, d, b, s) in enumerate(pend, 1):
            texto = enviados[d] if b != "original" else (z.CORPUS / f"{d}.txt").read_text(encoding="utf-8")
            fila = {"modelo": m, "doc": d, "brazo": b}
            try:
                r = p.peticion(base + "/api/chat", p.cuerpo_chat(por[m], "extraccion", s, texto, 1, 0.0))
                fila.update(ok=True, texto=r["message"]["content"])
                fallos = 0
            except Exception as exc:  # noqa: BLE001
                cuerpo = exc.read().decode("utf-8", "replace") if hasattr(exc, "read") else ""
                fila.update(ok=False, error=f"{exc} {cuerpo}"[:300])
                fallos += "repeat limit" not in cuerpo
                print(f"\n  fallo en {d} ({b}): {fila['error']}")
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
            fh.flush()
            if fallos >= 5:
                print("Cinco fallos seguidos: paro. Lo hecho queda guardado.")
                return 1
            if t0 is None:
                t0 = time.perf_counter()
            elif i > 1:
                resta = (time.perf_counter() - t0) / (i - 1) * (len(pend) - i) / 60
                print(f"\r{i}/{len(pend)}  {m}  quedan unos {resta:.0f} min      ", end="", flush=True)
    print()
    analizar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
