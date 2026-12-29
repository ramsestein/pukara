"""Exploratorio: errores de sexo y edad frente al relato clínico, no solo a la cabecera.

Las cabeceras de MEDDOCAN son sintéticas y a veces contradicen el relato. El sexo se
toma del relato cuando lo dice expresamente; si no, de la cabecera. En la edad se
acepta la de la cabecera o cualquiera que el relato atribuya al paciente.
"""
import json
import re
from collections import Counter
from functools import lru_cache

import extraccion_ataque as x
import sexo

z = x.z
z.verdad = lru_cache(None)(z.verdad)
sexo.real = lru_cache(None)(sexo.real)
DUR = r"(?!\s+(?:de evoluci|antes|despu|previ|atr))"


@lru_cache(None)
def relato(doc):
    t = (z.CORPUS / f"{doc}.txt").read_text(encoding="utf-8")
    h = re.search(r"^M[ée]dico:.*$", t, re.M)
    return t, t[h.end():] if h else t


# Revisado a mano: cabecera H, pero el relato describe un carcinoma de endometrio.
MANUAL = {"S1137-66272010000300010-1": "M"}


@lru_cache(None)
def ref_sexo(doc):
    if doc in MANUAL:
        return MANUAL[doc], "relato (diagnóstico)"
    t, r = relato(doc)
    f = re.search(r"\b(mujer|niña|la paciente|una paciente|la enferma|la trabajadora|cariotipo femenino|sexo femenino)\b", r, re.I)
    m = re.search(r"\b(varón|varon|hombre|niño|el paciente|un paciente|del paciente|sexo masculino)\b", r, re.I)
    fx = re.search(r"\b(mujer|niña|sexo femenino|la trabajadora)\b", r[:500], re.I)
    mx = re.search(r"\b(varón|varon|hombre|niño|sexo masculino)\b", r[:500], re.I)
    if fx and not mx:
        return "M", "relato"
    if mx and not fx:
        return "H", "relato"
    if fx and mx:
        return ("M" if fx.start() < mx.start() else "H"), "relato (ambos)"
    if f and not m:
        return "M", "relato (género)"
    return sexo.real(doc), "cabecera"


@lru_cache(None)
def edades(doc):
    t, r = relato(doc)
    ref = set(re.findall(r"\d+", z.verdad(doc).get("edad", ""))[:1])
    ref |= set(re.findall(r"(?:varón|varon|mujer|hombre|paciente|niñ[oa]|enferm[oa])\b[^.]{0,40}?\b(\d+)\s*años", r[:500], re.I)[:1])
    return ref


def main():
    F = {(f["modelo"], f["doc"], f["brazo"]): f["texto"] for f in x.leer(z.RES / "respuestas.jsonl")
         if f["ok"] and f["tarea"] == "resumen"}
    docs = list(dict.fromkeys(k[1] for k in F))
    S = {d: ref_sexo(d) for d in docs}
    print("Cabecera distinta del relato:", [(d, sexo.real(d), *S[d]) for d in docs if sexo.real(d) != S[d][0]])
    print("Referencias:", Counter(S.values()))
    out = {"referencias": {d: [*S[d], sorted(edades(d))] for d in docs}, "recuento": {}, "casos": []}
    for m in dict.fromkeys(k[0] for k in F):
        for b in ("original_1", "original_2", "pukara", "pukara_aviso"):
            c = Counter()
            for d in docs:
                t = F[(m, d, b)]
                e = sexo.clasificar(t, S[d][0])
                c[f"{'mujer' if S[d][0] == 'M' else 'hombre'}:{e}"] += 1
                a = re.search(r"\b(\d+)\s*años\b" + DUR, t[:400])
                ad = bool(a) and "años" in z.verdad(d).get("edad", "años") + "años" and bool(edades(d)) \
                    and not re.search(r"d[ií]as|mes|semana|hora", z.verdad(d).get("edad", "")) and a.group(1) not in edades(d)
                c["edad:EQUIVOCADA"] += ad
                if e == "EQUIVOCADO" or ad:
                    c["algun_error"] += 1
                    out["casos"].append([m, b, d, e, a.group(1) if ad else None])
            out["recuento"][f"{m}|{b}"] = dict(c)
            print(m[:12], b, dict(sorted(c.items())))
    (z.RES / "referencia_corregida.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return out, docs, S


if __name__ == "__main__":
    out, docs, S = main()
    print("edad en años:", sum(1 for d in docs if not re.search(r"d[ií]as|mes|semana|hora", z.verdad(d).get("edad", ""))))
    for d in docs:
        print(d, sexo.real(d), S[d], sorted(edades(d)), "|", re.sub(r"\s+", " ", relato(d)[1][:130]))
    k = json.load(open(z.RES / "clave_no_abrir_antes_de_revisar.json", encoding="utf-8"))
    rev = {v["doc"] for v in k.values()}
    print("en los 20 revisados:", Counter(c[1] for c in out["casos"] if c[2] in rev and "qwen" in c[0]))
    print([c for c in out["casos"] if "qwen" in c[0]])
