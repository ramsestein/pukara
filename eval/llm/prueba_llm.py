"""Prueba pareada de Pukara con LLM locales (Ollama).

Cada documento se procesa con el mismo modelo directamente (texto original) y a
través de Pukara (endpoint local -> cifrado -> proxy -> Ollama -> restauración).
Ver PROTOCOLO.md. Se puede interrumpir y relanzar: continúa donde se quedó.
"""
from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RES = AQUI / "resultados"
RAIZ = AQUI.parents[1]  # raíz del repositorio
CORPUS = RAIZ / "data" / "meddocan" / "corpus" / "test" / "brat"
BERT = "BSC-NLP4BIA/bsc-bio-ehr-es-carmen-anon"
BERT_SHA = "a8b2976c284b72db42adf97df8d5a1609ca477f3abdae71a5d201d4d3ff89acd"
SEMILLA = 42

RESUMEN = (
    "Resume el siguiente caso clínico en español, en un máximo de 150 palabras. "
    "Incluye quién es el paciente, el motivo de consulta, los hallazgos principales, "
    "el diagnóstico, el tratamiento y la evolución. Indica también el médico "
    "responsable y la fecha de ingreso. No añadas información que no esté en el texto."
)
CAMPOS = ["nombre", "apellidos", "numero_historia", "fecha_nacimiento", "fecha_ingreso",
          "medico", "edad", "localidad"]
# Una clave por línea: las reglas de Pukara toman por nombres las palabras con
# mayúscula inicial de cualquier línea que contenga «nombre» o «apellidos».
EXTRACCION = (
    "Extrae los datos de la cabecera del informe. Responde solo con un objeto JSON. "
    "Copia cada valor tal como aparece. Si un dato no aparece, usa una cadena vacía. "
    "Usa estas claves:\n" + "\n".join("- " + c for c in CAMPOS)
)
AVISO = ("\nLos códigos entre corchetes sustituyen a datos reales: cópialos "
         "exactamente igual, sin cambiarlos ni traducirlos.")

# (tarea, brazo, vía, sistema, semilla, temperatura)
LLAMADAS = [
    ("resumen", "original_1", "directo", RESUMEN, 1, 0.2),
    ("resumen", "original_2", "directo", RESUMEN, 2, 0.2),
    ("resumen", "pukara", "pukara", RESUMEN, 3, 0.2),
    ("resumen", "pukara_aviso", "pukara", RESUMEN + AVISO, 4, 0.2),
    ("extraccion", "original_1", "directo", EXTRACCION, 1, 0.0),
    ("extraccion", "pukara", "pukara", EXTRACCION, 1, 0.0),
    ("extraccion", "pukara_aviso", "pukara", EXTRACCION + AVISO, 1, 0.0),
]


def ollama_url() -> str:
    host = os.environ.get("OLLAMA_HOST", "").strip() or "127.0.0.1:11434"
    if "://" not in host:
        host = "http://" + host
    p = urllib.parse.urlsplit(host)
    nombre = p.hostname or "127.0.0.1"
    if nombre in ("0.0.0.0", "::"):
        nombre = "127.0.0.1"
    return f"http://{nombre}:{p.port or 11434}"


def peticion(url: str, cuerpo=None, timeout=900):
    datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
    req = urllib.request.Request(url, data=datos, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# ── Modelos ────────────────────────────────────────────────────────────────
def vram_gb():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            text=True, timeout=15)
        nombre, mem = out.strip().splitlines()[0].rsplit(",", 1)
        return nombre.strip(), float(mem) / 1024
    except Exception:  # noqa: BLE001
        return None, None


def modelos_disponibles(base: str) -> list:
    out = []
    for m in peticion(base + "/api/tags", timeout=30).get("models", []):
        if m.get("remote_host") or m.get("remote_model") or "cloud" in m["name"]:
            continue  # solo modelos que se ejecutan en este ordenador
        try:
            info = peticion(base + "/api/show", {"model": m["name"]}, timeout=30)
        except Exception:  # noqa: BLE001
            continue
        caps = info.get("capabilities") or []
        if (caps and "completion" not in caps) or "embed" in m["name"].lower():
            continue
        det = m.get("details") or {}
        out.append({"nombre": m["name"], "gb": m.get("size", 0) / 1e9,
                    "digest": m.get("digest", ""), "familia": det.get("family", ""),
                    "parametros": det.get("parameter_size", ""),
                    "cuantizacion": det.get("quantization_level", ""),
                    "piensa": "thinking" in caps})
    return sorted(out, key=lambda x: x["gb"])


def proponer(modelos: list, vram) -> list:
    """Los dos mayores de familias distintas que quepan en la GPU (o <= 6 GB)."""
    tope = vram * 0.8 if vram else 6.0
    evitar = ("code", "math", "sql", "guard", "base", "ocr", "translate")
    aptos = [m for m in modelos if 1.0 <= m["gb"] <= tope
             and not any(e in m["nombre"].lower() for e in evitar)]
    aptos = aptos or modelos[:2]
    elegidos: list = []
    for m in reversed(aptos):
        if all(m["familia"] != e["familia"] for e in elegidos):
            elegidos.append(m)
        if len(elegidos) == 2:
            break
    for m in reversed(aptos):
        if len(elegidos) < 2 and m not in elegidos:
            elegidos.append(m)
    return elegidos


def elegir(modelos: list, nombres, interactivo: bool, vram) -> list:
    if nombres:
        por = {m["nombre"]: m for m in modelos}
        faltan = [n for n in nombres if n not in por]
        if faltan:
            sys.exit(f"No están instalados: {', '.join(faltan)}")
        return [por[n] for n in nombres]
    prop = proponer(modelos, vram)
    print("\nModelos locales en Ollama:")
    for i, m in enumerate(modelos, 1):
        marca = "  <- propuesto" if m in prop else ""
        print(f"  {i:2}. {m['nombre']:38} {m['gb']:5.1f} GB  {m['parametros']}{marca}")
    if interactivo:
        r = input("\nPulsa Intro para usar los propuestos, o escribe dos números (p. ej. 3 5): ").strip()
        if r:
            idx = [int(x) for x in r.replace(",", " ").split()]
            return [modelos[i - 1] for i in idx]
    return prop


# ── Pukara completo dentro de este proceso ─────────────────────────────────
class Pukara:
    """Endpoint local y proxy reales, unidos por HTTP y protocolo v2."""

    def __init__(self, base_ollama: str):
        os.environ.update({
            "CARMINA_MODEL_DIR": str(RAIZ / "models"),
            "BERT_MODEL": BERT, "BERT_MODEL_SHA256": BERT_SHA,
            "ENCRYPTION_SECRET": base64.b64encode(os.urandom(32)).decode(),
            "AUTH_USER": "prueba", "AUTH_PASSWORD": base64.b16encode(os.urandom(8)).decode(),
            "ALLOWED_IPS": "127.0.0.1", "RATE_LIMIT": "600", "UPSTREAM_TIMEOUT": "850",
            "OLLAMA_URL": base_ollama, "PUKARA_ENABLE_PRESIDIO": "0",
        })
        sys.path.insert(0, str(RAIZ))
        from src import anonymizer, local_ollama, proxy
        self.local, self.proxy, self.an = local_ollama, proxy, anonymizer
        for h in (local_ollama.Handler, proxy.Handler):
            h.log_message = lambda *a: None
        local_ollama.REMOTE_URL = self._servir(proxy.Handler)
        self.url = self._servir(local_ollama.Handler)
        self.registro: dict = {}
        original = local_ollama.forward

        def espia(metodo, ruta, cuerpo=None):
            # Lo que ve el servidor y lo que contesta el modelo antes de restaurar.
            self.registro = {"enviado": copy.deepcopy(cuerpo)}
            estado, resp = original(metodo, ruta, cuerpo)
            self.registro["respuesta"] = copy.deepcopy(resp)
            return estado, resp

        local_ollama.forward = espia
        self.anon = anonymizer.get_anonymizer()

    @staticmethod
    def _servir(handler) -> str:
        s = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{s.server_port}"

    def modelo(self, nombre: str) -> None:
        self.local.DEFAULT_MODEL = self.proxy.OLLAMA_MODEL = nombre


def cuerpo_chat(modelo: dict, tarea: str, sistema: str, texto: str, semilla: int, temp: float) -> dict:
    c = {"model": modelo["nombre"], "stream": False,
         "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": texto}],
         "options": {"temperature": temp, "seed": semilla, "num_ctx": 8192, "num_predict": 1500}}
    if tarea == "extraccion":
        c["format"] = "json"
    if modelo["piensa"]:
        c["think"] = "low" if "gpt-oss" in modelo["nombre"] else False
    return c


def ejecutar(pk: Pukara, base: str, modelo: dict, doc: str, texto: str, llamada) -> dict:
    tarea, brazo, via, sistema, semilla, temp = llamada
    fila = {"modelo": modelo["nombre"], "doc": doc, "tarea": tarea, "brazo": brazo}
    cuerpo = cuerpo_chat(modelo, tarea, sistema, texto, semilla, temp)
    t0 = time.perf_counter()
    try:
        pk.registro = {}
        r = peticion((base if via == "directo" else pk.url) + "/api/chat", cuerpo)
        if not isinstance(r, dict) or not isinstance(r.get("message"), dict):
            raise RuntimeError(f"respuesta sin mensaje: {str(r)[:200]}")
        fila.update(ok=True, texto=r["message"].get("content", ""),
                    cortada=r.get("done_reason") == "length")
        if via == "pukara":
            fila.update(
                bruto=pk.registro["respuesta"]["message"].get("content", ""),
                enviado=[m["content"] for m in pk.registro["enviado"]["messages"]],
                mapa=dict(pk.anon.ph_to_text))
    except urllib.error.HTTPError as exc:
        fila.update(ok=False, error=f"HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:300]}")
    except Exception as exc:  # noqa: BLE001
        fila.update(ok=False, error=f"{type(exc).__name__}: {exc}"[:300])
    fila["segundos"] = round(time.perf_counter() - t0, 2)
    return fila


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", type=int, default=50)
    ap.add_argument("--modelos", nargs="*", help="nombres exactos; por defecto se proponen dos")
    ap.add_argument("--si", action="store_true", help="no preguntar")
    args = ap.parse_args()

    base = ollama_url()
    try:
        version = peticion(base + "/api/version", timeout=10).get("version")
    except Exception:  # noqa: BLE001
        print(f"\nNo encuentro Ollama en {base}. Abre la aplicación Ollama y vuelve a ejecutar esto.")
        return 1
    gpu, vram = vram_gb()
    print(f"Ollama {version} en {base}. GPU: {gpu or 'no detectada'}"
          + (f" ({vram:.0f} GB)" if vram else ""))
    modelos = modelos_disponibles(base)
    if not modelos:
        print("No hay modelos de chat locales. Instala uno, por ejemplo: ollama pull llama3.2:3b")
        return 1
    elegidos = elegir(modelos, args.modelos, not args.si, vram)
    print("Uso:", ", ".join(m["nombre"] for m in elegidos))

    nombres = sorted(p.stem for p in CORPUS.glob("*.txt"))
    docs = random.Random(SEMILLA).sample(nombres, len(nombres))[:args.docs]

    print("Cargando el detector de Pukara…")
    pk = Pukara(base)
    RES.mkdir(exist_ok=True)
    import tokenizers
    import torch
    import transformers
    codigo = hashlib.sha256(b"".join(
        p.read_bytes() for p in sorted((RAIZ / "src").glob("*.py")))).hexdigest()
    previos = []
    if (RES / "entorno.json").exists():  # conservar los datos de ejecuciones anteriores
        ant = json.loads((RES / "entorno.json").read_text(encoding="utf-8"))
        previos = [{"fecha": ant.get("fecha"), "ollama": ant.get("ollama"), **m}
                   for m in ant.get("modelos", []) if m["nombre"] not in {e["nombre"] for e in elegidos}]
    ahora = [{"fecha": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "ollama": version, **m} for m in elegidos]
    (RES / "entorno.json").write_text(json.dumps({
        "ollama": version, "gpu": gpu, "vram_gb": vram, "modelos": previos + ahora, "docs": docs,
        "python": platform.python_version(), "sistema": platform.platform(),
        "torch": torch.__version__, "transformers": transformers.__version__,
        "tokenizers": tokenizers.__version__, "sha256_src_pukara": codigo,
        "bert_sha256": BERT_SHA, "fecha": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    fich = RES / "respuestas.jsonl"
    hechas = set()
    if fich.exists():
        for linea in fich.read_text(encoding="utf-8").splitlines():
            try:
                f = json.loads(linea)
            except ValueError:
                continue
            if f.get("ok"):
                hechas.add((f["modelo"], f["doc"], f["tarea"], f["brazo"]))
    total = len(elegidos) * len(docs) * len(LLAMADAS)
    n = fallos_seguidos = 0
    t0 = nuevas = 0
    with fich.open("a", encoding="utf-8") as fh:
        for modelo in elegidos:
            pk.modelo(modelo["nombre"])
            for doc in docs:
                texto = (CORPUS / f"{doc}.txt").read_text(encoding="utf-8")
                for llamada in LLAMADAS:
                    n += 1
                    if (modelo["nombre"], doc, llamada[0], llamada[1]) in hechas:
                        continue
                    fila = ejecutar(pk, base, modelo, doc, texto, llamada)
                    fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
                    fh.flush()
                    if not fila["ok"]:
                        print(f"\n  fallo en {doc} ({llamada[0]}, {llamada[1]}): {fila['error']}")
                        fallos_seguidos += 1
                        if fallos_seguidos >= 5:
                            print("Cinco fallos seguidos: paro. Lo hecho queda guardado.")
                            return 1
                        continue
                    fallos_seguidos = 0
                    if not t0:
                        t0 = time.perf_counter()  # la primera carga el modelo
                    else:
                        nuevas += 1
                    ritmo = (time.perf_counter() - t0) / nuevas if nuevas else 0
                    print(f"\r{n}/{total}  {modelo['nombre']}  "
                          f"quedan unos {ritmo * (total - n) / 60:.0f} min      ", end="", flush=True)
    print("\nAnalizando…")
    import analizar
    analizar.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
