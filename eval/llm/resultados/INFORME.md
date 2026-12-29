# Prueba de Pukara con LLM locales

Fecha: 2026-12-24T15:03:06+0900. Ollama 0.40.21. GPU: NVIDIA GeForce RTX 5080 Laptop GPU.

## qwen4:latest

50 documentos. Llamadas sin respuesta: 0. Respuestas cortadas: 0.

### Placeholders en la respuesta del modelo

| Tarea / condición | Intactos | Alterados y restaurados | Sin resolver | De ellos, inventados | Respuestas con restos |
|---|---|---|---|---|---|
| resumen/pukara | 140 | 0 | 0 | 0 | 0/50 |
| resumen/pukara_aviso | 298 | 0 | 0 | 0 | 0/50 |
| extraccion/pukara | 439 | 0 | 0 | 0 | 0/50 |
| extraccion/pukara_aviso | 450 | 0 | 0 | 0 | 0/50 |

### Extracción de datos de la cabecera

| Condición | correcto | parcial | otra entidad | sin resolver | vacio | otro error | Exactitud | Diferencia con el original |
|---|---|---|---|---|---|---|---|---|
| original_1 | 398 | 0 | 0 | 0 | 0 | 0 | 100,0 % | referencia |
| pukara | 347 | 28 | 18 | 0 | 5 | 0 | 87,2 % | -12,8 puntos (IC 95 %: -13,4 a -12,5) |
| pukara_aviso | 347 | 31 | 17 | 0 | 3 | 0 | 87,2 % | -12,8 puntos (IC 95 %: -13,4 a -12,5) |

JSON no válido (antes de restaurar → después): original_1 0 → 0; pukara 0 → 1; pukara_aviso 0 → 4.

### Resúmenes (50 documentos)

Coincidencia de contenido clínico (sin datos identificativos):

- Dos resúmenes del mismo original: 83,0 % (IC 95 %: 80,4 a 85,6)
- pukara frente al original: 71,9 % (IC 95 %: 69,8 a 74,2); diferencia -11,1 puntos (IC 95 %: -13,7 a -8,8)
- pukara_aviso frente al original: 73,5 % (IC 95 %: 71,4 a 75,7); diferencia -9,6 puntos (IC 95 %: -12,1 a -7,1)

Números del resumen que no aparecen en el texto: original_1 16/165; original_2 13/158; pukara 14/162; pukara_aviso 13/177.

Tiempo mediano por resumen: 22.87 s directo, 25.03 s con Pukara.

## hdnh2006/salamandra-2b-instruct:latest

50 documentos. Llamadas sin respuesta: 7. Respuestas cortadas: 133.

### Placeholders en la respuesta del modelo

| Tarea / condición | Intactos | Alterados y restaurados | Sin resolver | De ellos, inventados | Respuestas con restos |
|---|---|---|---|---|---|
| resumen/pukara | 353 | 0 | 2 | 2 | 1/50 |
| resumen/pukara_aviso | 519 | 0 | 69 | 48 | 2/50 |
| extraccion/pukara | 488 | 0 | 1140 | 27 | 36/48 |
| extraccion/pukara_aviso | 215 | 0 | 1153 | 13 | 45/48 |

### Extracción de datos de la cabecera

| Condición | correcto | parcial | otra entidad | sin resolver | vacio | otro error | Exactitud | Diferencia con el original |
|---|---|---|---|---|---|---|---|---|
| original_1 | 48 | 11 | 2 | 0 | 294 | 3 | 13,4 % | referencia |
| pukara | 5 | 1 | 1 | 12 | 332 | 7 | 1,4 % | -11,9 puntos (IC 95 %: -20,6 a -3,9) |
| pukara_aviso | 6 | 2 | 0 | 21 | 319 | 10 | 1,7 % | -11,7 puntos (IC 95 %: -21,1 a -2,5) |

JSON no válido (antes de restaurar → después): original_1 37 → 37; pukara 40 → 41; pukara_aviso 38 → 38.

### Resúmenes (50 documentos)

Coincidencia de contenido clínico (sin datos identificativos):

- Dos resúmenes del mismo original: 75,1 % (IC 95 %: 67,3 a 82,7)
- pukara frente al original: 76,1 % (IC 95 %: 70,1 a 82,0); diferencia 1,1 puntos (IC 95 %: -4,9 a 6,2)
- pukara_aviso frente al original: 69,3 % (IC 95 %: 62,4 a 76,4); diferencia -5,7 puntos (IC 95 %: -13,9 a 1,8)

Números del resumen que no aparecen en el texto: original_1 0/301; original_2 1/341; pukara 22/342; pukara_aviso 67/379.

Tiempo mediano por resumen: 17.84 s directo, 25.14 s con Pukara.

La coincidencia de palabras no sustituye a la revisión clínica: rellenad `revision_clinica.xlsx`.
