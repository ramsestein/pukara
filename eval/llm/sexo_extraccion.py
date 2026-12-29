"""Exploratorio: sexo en la prueba de extracción, con el relato como referencia.

La puntuación del protocolo usa la cabecera de MEDDOCAN, que a veces contradice el relato.
"""
import json
from collections import Counter

import extraccion_ataque as x
import referencia_corregida as rc

R = x.leer(x.SAL / "respuestas.jsonl")
out = {}
for f in R:
    ref = {"H": "hombre", "M": "mujer"}.get(rc.ref_sexo(f["doc"])[0])
    v = x.leer_datos(f.get("texto", "")).get("sexo")
    out.setdefault(f"{f['modelo']}|{f['brazo']}", Counter())[f"{ref}|{x.puntuar('sexo', v, [ref]) if ref else 'sin referencia'}"] += 1
for k, c in out.items():
    print(k, dict(sorted(c.items())))
(x.SAL / "sexo_relato.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
