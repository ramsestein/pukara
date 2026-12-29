"""Análisis exploratorio: ¿el resumen conserva el sexo del paciente?"""
import json
import re
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]  # raíz del repositorio
CORPUS = RAIZ / "data" / "meddocan" / "corpus" / "test" / "brat"
F = re.compile(r"\b(mujer|niña|femenin[oa]|la paciente|sexo f)\b", re.I)
M = re.compile(r"\b(varón|varon|hombre|niño|masculino|el paciente)\b", re.I)
# Solo sustantivos explícitos: «el paciente» puede ser genérico.
FX = re.compile(r"\b(mujer|niña|femenin[oa])\b", re.I)
MX = re.compile(r"\b(varón|varon|hombre|niño|masculino)\b", re.I)


def real(doc):
    t = (CORPUS / f"{doc}.txt").read_text(encoding="utf-8")
    m = re.search(r"Sexo\s*:\s*([HM])\b", t)
    return m.group(1) if m else None


def clasificar(texto, sexo):
    ini = texto[:400]
    f, m = FX.search(ini), MX.search(ini)
    if not f and not m:
        return "no_consta"
    dicho = "M" if f and (not m or f.start() < m.start()) else "H"
    return "correcto" if dicho == sexo else "EQUIVOCADO"


def main():
    c, casos = Counter(), []
    for linea in (AQUI / "resultados" / "respuestas.jsonl").read_text(encoding="utf-8").splitlines():
        f = json.loads(linea)
        if f.get("ok") and f["tarea"] == "resumen":
            s = real(f["doc"])
            if s:
                e = clasificar(f["texto"], s)
                c[(f["modelo"], f["brazo"], s, e)] += 1
                if e == "EQUIVOCADO":
                    casos.append((f["modelo"], f["brazo"], f["doc"], s, f["texto"][:170].replace("\n", " ")))
    for k, v in sorted(c.items()):
        print(*k, v)
    (AQUI / "resultados" / "sexo.json").write_text(json.dumps(
        {"recuento": [[*k, v] for k, v in sorted(c.items())], "casos": casos},
        indent=1, ensure_ascii=False), encoding="utf-8")
    return casos


if __name__ == "__main__":
    for x in main():
        print(x)
