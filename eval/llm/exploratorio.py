"""Análisis exploratorios, decididos después de ver las respuestas (ver PROTOCOLO.md)."""
import json
import re
from collections import Counter
from pathlib import Path

import extraccion_ataque as x
import sexo

z = x.z
RES = Path(__file__).resolve().parent / "resultados"


def main():
    filas = [f for f in x.leer(RES / "respuestas.jsonl")]
    ok = {(f["modelo"], f["doc"], f["tarea"], f["brazo"]): f for f in filas if f["ok"]}
    modelos = list(dict.fromkeys(f["modelo"] for f in filas))
    docs = list(dict.fromkeys(f["doc"] for f in filas))
    out = {}
    for m in modelos:
        r = out[m] = {}
        for b in ("original_1", "original_2", "pukara", "pukara_aviso"):
            c, s = Counter(), Counter()
            for d in docs:
                t = ok[(m, d, "resumen", b)]["texto"]
                sx, ref = sexo.real(d), z.verdad(d).get("edad", "")
                if sx:
                    s[f"{'mujer' if sx == 'M' else 'hombre'}:{sexo.clasificar(t, sx)}"] += 1
                n = re.fullmatch(r"(\d+)(?:\s*años)?", ref.strip())
                if n:
                    # Edad dicha: «N años» que no sea una duración.
                    e = re.search(r"\b(\d+)\s*años\b(?!\s+(?:de evoluci|antes|despu|previ|atr))", t[:400])
                    c["no_consta" if not e else "igual" if e.group(1) == n.group(1) else "DISTINTA"] += 1
            r[f"resumen/{b}"] = {"sexo": dict(sorted(s.items())), "edad": dict(c)}
        for b in ("original_1", "pukara", "pukara_aviso"):
            c, campo = Counter(), Counter()
            for d in docs:
                f = ok.get((m, d, "extraccion", b))
                datos = x.leer_datos(f["texto"]) if f else {}
                todas = {z.norma(a[3]) for a in z.anotaciones(d)}
                for k, v in z.verdad(d).items():
                    e = z.clasificar(datos.get(k, ""), v, todas - {z.norma(v)})
                    c[e] += 1
                    campo[f"{k}:{e}"] += 1
            r[f"extraccion_tolerante/{b}"] = {**c, "campos": sum(c.values()), "por_campo": dict(sorted(campo.items()))}
        for t in ("resumen", "extraccion"):
            for b in ("pukara", "pukara_aviso"):
                c, n = Counter(), 0
                for d in docs:
                    f = ok.get((m, d, t, b))
                    if not f:
                        continue
                    n += 1
                    tipos = set()
                    for p in set(z.RESTO.findall(f["texto"])):
                        nucleo = "[" + p.strip("[] ") + "]"
                        tipos.add("sin_corchetes" if not p.startswith("[") and nucleo in f["mapa"]
                                  else "numero_inventado" if z.EXACTO.fullmatch(nucleo) else "otro")
                    c.update(tipos)
                r[f"restos/{t}/{b}"] = {"respuestas": n, **c}
    (RES / "exploratorio.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
