"""Exploratorio: origen de las edades falsas escritas por el modelo."""
import json
import re
from collections import Counter

import extraccion_ataque as x

z = x.z
c, casos = Counter(), []
for f in x.leer(z.RES / "respuestas.jsonl"):
    if not f["ok"] or f["tarea"] != "resumen" or not f["brazo"].startswith("pukara"):
        continue
    ref = re.fullmatch(r"(\d+)(?:\s*años)?", z.verdad(f["doc"]).get("edad", "").strip())
    e = re.search(r"\b(\d+)\s*años\b(?!\s+(?:de evoluci|antes|despu|previ|atr))", f["texto"][:400])
    if not ref or not e or e.group(1) == ref.group(1):
        continue
    n, env = e.group(1), f["enviado"][1]
    nass = re.search(r"S:\s*(\d{2})\b", env) or re.search(r"NASS\s*:\s*(\d{2})\b", env)
    if not re.search(rf"\b{n}\s*años", f["bruto"][:400]):
        k = "otro placeholder de edad"
    elif nass and nass.group(1) == n:
        k = "fragmento del n.º de la Seguridad Social"
    elif re.search(rf"\b{n}\b", re.sub(r"\[[^\]]*\]", " ", env)):
        k = "otro número del texto enviado"
    else:
        k = "no está en el texto enviado"
    c[(f["modelo"], f["brazo"], k)] += 1
    casos.append({"modelo": f["modelo"], "brazo": f["brazo"], "doc": f["doc"], "real": ref.group(1), "dicha": n, "origen": k})
(z.RES / "origen_edad.json").write_text(json.dumps(casos, indent=1, ensure_ascii=False), encoding="utf-8")
for k, v in sorted(c.items()):
    print(*k, v, sep=" | ")
