# PROTOCOL.md — Protocolo de evaluación de Pukara (v2)

**Estado:** congelado. Ninguna definición de métrica, partición o regla de
decisión cambia después del commit que congela este documento.
**Hash de congelado:** `3044045e5ad1e2d4c2464aad576be4b8539da127` (el commit
que contiene este documento; este commit de seguimiento solo registra el hash,
sin cambiar ninguna definición).
**Fecha:** 2026-09-19.

Este protocolo regula la segunda pasada de evaluación. Todo ajuste del detector
se hace mirando **solo** `train` y `dev`; `test` es intocable hasta la Fase G.

---

## 1. Particiones

| Partición | Documentos | Uso | Reportable |
|---|---|---|---|
| `train` | 500 | Origen de las regex (primera pasada). **Quemado.** | **No** |
| `dev` | 250 | Desarrollo, diagnóstico y ablaciones. | No (solo para mostrar cómo se eligió la configuración) |
| `test` | 250 | **Única partición reportada.** Una sola ejecución final. | **Sí** |

Notas de historia:

- `test` se ejecutó **en la primera pasada** para detectar bugs del arnés (las
  regex no se procesaban; las reglas EMAIL/URL no se ejecutaban). Desde este
  protocolo, `test` **no vuelve a ejecutarse** hasta la Fase G.
- Si por error se ejecuta `test` antes de la Fase G, se declara en el handoff;
  no se oculta.

## 2. Fusión de clases de persona en `NAME`

Se evalúa como una sola clase `NAME` la unión de:

- `NOMBRE_PERSONAL_SANITARIO`
- `NOMBRE_SUJETO_ASISTENCIA`
- `DOCTOR` (etiqueta de la regex "Dr./Dra. X")

**Justificación (antes de medir):** para seudonimizar, cualquier nombre de
persona recibe exactamente el mismo tratamiento (se sustituye por un placeholder
de tipo persona). Distinguir el rol no cambia el anonimizado ni el riesgo. El
modelo CARMEN, además, no tiene clase de paciente: emite los nombres de paciente
como `NOMBRE_PERSONAL_SANITARIO`, por lo que la fusión evita penalizar una
predicción correcta por una etiqueta de rol que el anonimizador ignora.

**Desglose por clase original (corregido el 28-12-2026, ver §9):** este
protocolo preveía publicar también los resultados de `NOMBRE_PERSONAL_SANITARIO`
y `NOMBRE_SUJETO_ASISTENCIA` por separado, en un campo `per_class_original` de
`meddocan.json`. No se incluyó en la v1.2.1. Desde la v1.2.2 lo calcula
`eval/original_classes.py` para todas las clases originales y para Presidio.

## 3. Métricas (definiciones exactas)

Todas las cifras agregadas llevan **IC 95 % bootstrap por documento, 1.000
remuestreos, semilla 42** (percentiles 2.5 / 97.5 de la media muestral).

### 3.1 Palabra (PHI/no-PHI binario)

Tokenización por espacios en blanco (`\S+`). Un token es PHI si **se solapa**
(overlap) con algún span gold; es predicho-PHI si se solapa con algún span
predicho. P/R/F1 micro sobre el total de tokens de todos los documentos.

### 3.2 Span estricto y relajado (por clase)

Sobre spans unificados (ver taxonomía en `src/anonymizer.py`):

- **Estricto:** TP si `start` y `end` coinciden exactamente entre un span gold y
  un span predicho **de la misma clase**; apareamiento 1:1 (cada span gold se
  empareja a lo sumo con un span predicho y viceversa).
- **Relajado:** TP si un span gold **se solapa** (overlap) con un span predicho
  **de la misma clase**, apareamiento 1:1. No exige coincidencia exacta de
  bordes.
- **Binario (sin clase):** además, el span estricto/relajado binario (PHI sin
  etiqueta) se reporta como `span_strict` / `span_relaxed` globales.

**Evaluador oficial de MEDDOCAN:** el script oficial
(`data/meddocan/scripts/CODALAB-Evaluation-script/`) evalúa sobre el *tagset
original* de MEDDOCAN y su subtask-2 "merged" usa una regla de fusión por
adyacencia no alfanumérica. Como Pukara evalúa la taxonomía unificada, la
implementación propia es la autoritativa para este protocolo. **Corregido el
28-12-2026 (ver §9):** el protocolo preveía validarla contra el oficial en un
subconjunto, con un script `eval/official_check.py`. Esa validación no se hizo y
el script no existe. Las cifras de este repositorio no se han contrastado con el
evaluador oficial.

### 3.3 Neutralización label-agnostic

% de spans gold cubiertos por **cualquier** predicción que se solape, sin exigir
que la etiqueta predicha sea correcta. Un span no cubierto es un span de PHI que
sale en claro; una etiqueta equivocada **no** filtra datos.

### 3.4 Leakage por documento (dos definiciones, ambas reportadas siempre)

Un documento **filtra** si existe al menos un span gold (de las clases que
cuentan en cada definición) que no se solapa con ninguna predicción.

- **(a) Amplia (principal):** las 7 clases de la primera versión —
  `EMAIL, FAMILY, NAME, ID, PHONE, URL, PROFESSIONAL`.
- **(b) Estricta:** identificadores directos — `EMAIL, NAME, PHONE, ID`.

Ambas se reportan siempre, en `eval/results/*.json` (`leakage.wide` y
`leakage.direct`) y en `docs/metrics.md`. La amplia es la principal. No se elige
la estricta como principal: reportar solo identificadores directos subestimaría
el riesgo para clases como `PROFESSIONAL` (p. ej. "oncóloga del Hospital X")
que también re-identifican.

### 3.5 Conceptos clínicos (Fase E)

% de menciones gold de enfermedad/fármaco que quedan **byte a byte intactas**
tras la seudonimización, por corpus (DisTEMIST, PharmaCoNER) y por tipo de
concepto. IC bootstrap, semilla fija.

### 3.6 Restauración (Fase D)

- **Round-trip exacto:** `deanonymize(anonymize(x)) == x` byte a byte. Fallo =
  bug, no métrica.
- **Robustez:** % de restauraciones correctas por tipo de perturbación (modo de
  restauración único: `strict`; ver §3.7 de la cuarta pasada).
- **Restauraciones espurias:** falsos positivos de la regex de restauración
  sobre texto que contiene corchetes/guiones bajos legítimos (p. ej. JSON,
  código), por composición de la muestra.

### 3.7 Estimadores de IC (cuarta pasada)

Cada métrica con IC usa el estimador coherente con su definición:

| Métrica | Estimador | Función |
|---|---|---|
| F1 a nivel de palabra (agregado) | cociente agregado TP/FP/FN remuestreado | `bootstrap_f1_ci` |
| F1 de span (estricto/relajado, agregado) | cociente agregado TP/FP/FN remuestreado | `bootstrap_f1_ci` |
| Neutralización de PHI (cubiertos/total) | cociente agregado `sum/sum` | `bootstrap_ratio_ci` |
| Sobre-redacción (tokens no-PHI alterados) | cociente agregado `sum/sum` | `bootstrap_ratio_ci` |
| Espurias: % de caracteres alterados | cociente agregado `sum/sum` | `bootstrap_ratio_ci` |
| Leakage por documento (wide/direct/any) | media por documento (0/1) | `bootstrap_ci` |
| Atribución de leakage por clase | media por documento (0/1) | `bootstrap_ci` |
| Espurias: % de textos alterados | media por muestra (0/1) | `bootstrap_ci` |

Regla para el futuro: los scripts guardan TP/FP/FN y numerador/denominador por
documento en el JSON (`per_doc`), de modo que ningún IC vuelva a requerir
re-ejecución. `meddocan.json` (Pukara test) se re-ejecutó una vez con el
detector congelado para capturar esos datos (ver `docs/dev/handoff.md`).

## 4. Reglas de decisión (Fase C)

- **Cambios permitidos en Fase C** (mirando solo `train`+`dev`): regex,
  umbral BERT, lista blanca, mapeo de etiquetas (no de métricas). **Prohibido**
  añadir nombres/entidades concretas de `dev` a ninguna lista.
- **Configuración final:** se elige maximizando **F1 relajado en `dev`**
  (binario, sin clase), con **leakage amplio en `dev`** como desempate. Si dos
  configuraciones empatan en F1, gana la de menor leakage amplio.
- La configuración elegida se congela con el tag **`eval-frozen-v1`**. Desde ese
  tag no se toca `src/anonymizer.py`, las regex ni la lista blanca.

## 5. Integridad de los resultados

- Cada JSON lleva `code_revision` = `git rev-parse HEAD` **en el momento de
  ejecutar**, además de `model.revision`, `weights_sha256`, `seed`, `generated`
  (fecha UTC) y `dirty`.
- Un test comprueba que el árbol está limpio (`git status --porcelain` vacío);
  si no lo está, marca el JSON con `"dirty": true`.
- Ninguna cifra se escribe a mano en `docs/metrics.md`: se genera con
  `make eval` desde `eval/results/*.json`.

## 6. Integración de Presidio y baseline (escrito antes de ejecutar)

**Integración en el detector (cambio de arquitectura de la Fase C).** El
detector puede ejecutarse con un tercer componente, **Presidio**, activable con
`PUKARA_ENABLE_PRESIDIO=1` (desactivado por defecto). Presidio contribuye solo
con tres clases del conjunto unificado, y **solo rellena huecos**: sus spans se
añaden únicamente si no solapan con lo ya detectado por BERT+regex (en solape
ganan BERT+regex).

| Entidad Presidio | Unificado (integración) |
|---|---|
| `PERSON` | `NAME` |
| `EMAIL_ADDRESS` | `EMAIL` |
| `LOCATION` | `LOCATION` (países y ciudades; spaCy no distingue) |

**Decisión de configuración (aplicando §4).** Con los datos de ablación en
`dev`, el criterio (§4, F1 relajado con leakage amplio de desempate) elige
**BERT + regex sin Presidio**: F1 relajado 0,7997 (frente a 0,7478 con
Presidio), word F1 0,8548 (frente a 0,8198), leakage amplio 0,104 (frente a
0,084). Presidio baja la F1 por sobre-redacción de `es_core_news_lg`. El
criterio preinscrito (§4) decide por sí solo la configuración (F1 relajado en
`dev`, con leakage amplio de desempate), sin asumir ninguna premisa sobre el
texto de entrada.
Por tanto:

- **Configuración congelada en `eval-frozen-v2`:** BERT + regex, Presidio **off**
  por defecto.
- **Presidio se mantiene como extra accionable** para las entidades clave
  (nombre, email, país).

**Baseline standalone (tercera pasada).** La fila "Presidio" de las tablas se
genera **con este mismo evaluador** desde `eval/results/presidio_meddocan.json`
y `eval/results/presidio_carmen.json` (`python -m eval.meddocan --mode presidio`
y `python -m eval.carmen --mode presidio`): misma tokenización y mismas métricas
que Pukara (palabra, span estricto/relajado, neutralización, leakage amplio y
directo, IC bootstrap con semilla 42), spaCy `es_core_news_lg` y el mapeo
completo `PRESIDIO_TO_UNIFIED` de `src/presidio.py`. Las clases de Presidio que
quedan **sin mapear** se documentan en el campo `presidio_meta.unmapped_entity_types`
de cada JSON. La integración opcional en el pipeline usa solo
`PERSON`/`EMAIL_ADDRESS`/`LOCATION` (tabla de arriba); el mapeo completo al
conjunto unificado para referencias externas está en `src/presidio.py`
(`PRESIDIO_TO_UNIFIED`).

El repositorio de origen `ramsestein/presidio_carmen` se cita **solo** como
evaluación de referencia, no como baseline de la tabla: usó `es_core_news_md`
sobre 1.000 documentos con Jaccard de caracteres, por lo que **no es comparable
fila a fila** con las cifras de este protocolo.

**Baseline Presidio configurado para español (`presidio_es`, cuarta pasada).**
El modo `presidio` queda intacto como *out-of-the-box*; `presidio_es` reproduce
"lo que un usuario obtendría configurando el idioma correctamente", sin
reconocedores personalizados ni listas propias. Configuración escrita **antes**
de ejecutar (versiones: Presidio `presidio_analyzer` 2.2.364, spaCy 3.8.16,
`es_core_news_lg`):

- Reconocedores predefinidos de `es` (cargados con
  `registry.load_predefined_recognizers(nlp_engine=…, languages=["es"])`).
- `PhoneRecognizer(supported_regions=("ES", "US", "GB", "DE", "FR", "IT", "PT"))`
  — el defecto no incluye `ES`; `GB` es el código válido de
  `python-phonenumbers` (no `UK`).
- Mapeo `PRESIDIO_ES_TO_UNIFIED`:

| Entidad Presidio | Unificado | Decisión |
|---|---|---|
| `PERSON` | `NAME` | persona |
| `LOCATION` | `LOCATION` | lugar |
| `ORGANIZATION` | `ORGANIZATION` | `SpacyRecognizer` emite `ORGANIZATION` (no `ORG`); corregido |
| `AGE` | `AGE` | edad |
| `DATE_TIME` | `DATE` | fecha/hora |
| `PHONE_NUMBER` | `PHONE` | teléfono |
| `EMAIL_ADDRESS`, `EMAIL` | `EMAIL` | correo |
| `URL` | `URL` | enlace |
| `ES_NIF` | `ID` | DNI/NIF español |
| `ES_NIE` | `ID` | NIE español |
| `IBAN_CODE` | `ID` | cuenta bancaria UE |
| `CREDIT_CARD` | `ID` | tarjeta |
| `NRP` | `OTHER` | nacionalidad, religión o grupo político (corregido, ver §9) |
| `MEDICAL_LICENSE` | `ID` | licencia médica |
| `ID` | `ID` | `SpacyRecognizer` |
| `IP_ADDRESS`, `MAC_ADDRESS`, `CRYPTO` | — (sin mapear) | no son identificadores de persona |

Reconocedores ES cargados (entidades): `CreditCardRecognizer` (CREDIT_CARD),
`EsNifRecognizer` (ES_NIF), `EsNieRecognizer` (ES_NIE), `CryptoRecognizer`
(CRYPTO), `DateRecognizer` (DATE_TIME), `EmailRecognizer` (EMAIL_ADDRESS),
`IbanRecognizer` (IBAN_CODE), `IpRecognizer` (IP_ADDRESS),
`MedicalLicenseRecognizer` (MEDICAL_LICENSE), `MacAddressRecognizer`
(MAC_ADDRESS), `PhoneRecognizer` (PHONE_NUMBER), `UrlRecognizer` (URL),
`SpacyRecognizer` (NRP, ORGANIZATION, LOCATION, PERSON, AGE, DATE_TIME, ID,
PHONE_NUMBER, EMAIL).

Las cifras van a `eval/results/presidio_es_meddocan.json`,
`eval/results/presidio_es_carmen.json` y
`eval/results/over_redaction_test_presidio_es.json`, con las mismas métricas e
IC que el resto (fase 2).

Neutralización y leakage de Presidio (integración y baseline) se calculan **sin
depender de la etiqueta**, con el mismo evaluador que Pukara.

## 7. Fases descartadas

- **Fase E (retención de conceptos clínicos, DisTEMIST/PharmaCoNER): descartada.**
  Pukara no es específico del dominio clínico: su detector y su formato de
  entrada son agnósticos de dominio, por lo que una métrica de retención de
  conceptos médicos sesgaría la evaluación hacia ese dominio. La métrica
  agnóstica que la sustituye es la **sobre-redacción de tokens no-PHI**
  (`eval/over_redaction.py`): % de tokens que no son PHI en gold y quedan dentro
  de un span predicho. No bloquea el release. Si se retoma, verificar antes que
  ninguno de los dos corpus formó parte del entrenamiento del modelo CARMEN.

## 8. Re-ejecución v1.2.1 (noviembre de 2026)

`test` se volvió a ejecutar **con la misma configuración congelada** (regex,
umbral, lista blanca y mapeo sin cambios; `tests/test_frozen_detector.py`) para
corregir un defecto **de entorno**: en las ejecuciones de septiembre BERT solo
procesó la primera ventana de 512 tokens de cada documento. Causa, evidencia y
resultados archivados en `eval/results/archive_2026-09/README.md`.

- Todas las cifras reportables proceden de esta re-ejecución (entorno en
  `requirements-client.lock`; versiones registradas en `environment` de cada
  JSON).
- Se añaden dos métricas **complementarias** que no sustituyen a las de la §3:
  cobertura estricta por anotación (`strict_coverage`: unión de intervalos
  realmente retirados, en offsets originales, sin exigir bordes ni etiqueta) y
  round-trip sin LLM sobre test (`roundtrip_no_llm`).
- CARMEN-I no se re-ejecutó ni se reporta en v1.2.1 (el modelo se entrenó con
  CARMEN-I y el corpus requiere acceso acreditado); quien tenga acceso puede
  ejecutar `make eval-carmen`.
- El coste (`cost.json`) se volvió a medir; el hardware queda declarado en el
  propio JSON y difiere del de la v1.2.0.

## 9. Correcciones a este protocolo (28 de diciembre de 2026, v1.2.2)

Durante la revisión por pares se encontraron tres afirmaciones incorrectas. No
cambia ninguna cifra publicada.

- **§2, `per_class_original`:** el desglose por clase original estaba previsto y
  faltaba. Se añade en `eval/original_classes.py`, calculado durante la revisión
  por pares, después de conocer los resultados agregados. Solo incluye medidas
  sin etiqueta (neutralización y retirada completa), porque el detector predice
  clases unificadas y no permite calcular precisión ni F1 por clase original.
- **§3.2, `eval/official_check.py`:** la validación contra el evaluador oficial
  de MEDDOCAN estaba prevista y no se hizo. El script nunca existió en el
  repositorio.
- **§6, `NRP`:** se asignaba a `ID` como si fuera un número de pasaporte. En
  Presidio designa nacionalidad, religión o grupo político, y ahora se asigna a
  `OTHER`. Al repetir la detección de Presidio sobre los 250 documentos de
  `test`, ninguna de las dos configuraciones emitió esa entidad.
