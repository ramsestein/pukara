# Protocolo de la prueba con LLM

Escrito el 24 de diciembre de 2026, antes de obtener ninguna respuesta de un LLM real.

## Pregunta

¿Cambia la respuesta de un LLM cuando el texto pasa por Pukara, más allá de lo que ya varía el modelo por sí solo?

## Diseño

- **Textos:** 50 documentos de MEDDOCAN test, elegidos al azar (semilla 42). El detector no se ajusta con ellos.
- **Modelos:** dos modelos locales de Ollama, elegidos antes de ver respuestas. Por defecto, los dos mayores de familias distintas que ocupen menos del 80 % de la memoria de la GPU.
- **Vía directa:** el modelo recibe el texto original.
- **Vía Pukara:** endpoint local, cifrado, proxy, Ollama y restauración, con el código de la v1.2.2. Todo funciona en un mismo ordenador y proceso, conectado por HTTP local.
- **Mismo modelo, instrucción y parámetros** en las dos vías.

| Tarea | Condiciones | Temperatura |
|---|---|---|
| Resumen de 150 palabras | Original (dos veces, con semillas distintas), Pukara, Pukara con aviso | 0,2 |
| Extracción de 8 datos de la cabecera en JSON | Original, Pukara, Pukara con aviso | 0 |

El «aviso» es una frase que pide copiar los códigos entre corchetes sin cambiarlos. Pukara no la añade por sí mismo, así que la condición principal es la que no la lleva.

## Medidas

1. **Placeholders en la respuesta:** intactos, alterados pero restaurados, sin resolver e inventados.
2. **Extracción:** cada dato se compara con la anotación de MEDDOCAN. Se clasifica como correcto, parcial, de otra entidad, sin resolver, vacío u otro error. «De otra entidad» es la restauración incorrecta que preocupa a los revisores. También se cuenta cuántas respuestas dejan de ser JSON válido al restaurar.
3. **Resumen:** coincidencia (F1) de palabras de contenido y números, sin datos identificativos. Se compara la coincidencia entre Pukara y el original con la que hay entre dos resúmenes del mismo original.
4. **Revisión clínica ciega:** 20 pares de resúmenes en orden aleatorio, valorados por dos clínicos.

Los intervalos son bootstrap por documento (2.000 remuestreos, semilla 42). No se fija un margen de equivalencia: la prueba describe diferencias y no demuestra ausencia de efecto.

## Límites

- MEDDOCAN tiene los identificadores en una cabecera estructurada; no representa notas libres.
- La coincidencia de palabras no mide si el resumen es clínicamente correcto. Para eso está la revisión ciega.
- La revisión no es ciega si queda algún placeholder visible en el resumen.
- Un modelo pequeño no representa a los grandes.

## Decisión tomada al preparar la prueba

Las reglas de Pukara toman por nombres las palabras con mayúscula inicial de cualquier línea que contenga «nombre» o «apellidos». La primera versión de la instrucción de extracción perdía así palabras como «Extrae» y «Copia». Se reformuló con una clave por línea, antes de usar ningún LLM. En un uso real, ese efecto puede degradar las instrucciones del usuario.

## Cambios después de empezar (24 de diciembre de 2026)

- El primer modelo fue `qwen4:latest`, elegido por el investigador, y no el propuesto por defecto.
- Vistos los resultados de ese modelo, se decidió añadir un modelo Salamandra pequeño como caso desfavorable. No sustituye al primero: se informan los dos.
- Vistos los resúmenes del primer modelo, se añadió un análisis **exploratorio**: si el resumen atribuye al paciente el sexo que consta en la cabecera.
- Cada modelo tiene su propia hoja de revisión ciega de 20 pares.
- Salamandra copia el texto en lugar de resumirlo y su JSON sale cortado. `INFORME_segun_protocolo.md` conserva las cifras según el plan original. Se añadió una lectura tolerante del JSON (`exploratorio.py`), aplicada a los dos modelos; en Qwen no cambia nada.
- También son exploratorios el análisis de la edad y el del origen de las edades falsas (`origen_edad.py`).
- 28 de diciembre: la referencia de sexo y edad pasa a ser el relato clínico, y la cabecera solo cuando el relato no lo aclara (`referencia_corregida.py`). Cinco cabeceras contradecían el relato o no daban el sexo. Sustituye a los recuentos de `sexo.py` y `exploratorio.py`.
- La revisión ciega de los resúmenes de Qwen la hizo un clínico y no dos.
