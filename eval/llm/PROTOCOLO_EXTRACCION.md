# Protocolo de la prueba de extracción

Escrito el 24 de diciembre de 2026, después de ver los resúmenes de Qwen y antes de ejecutar esta prueba.

## Pregunta

La probabilidad de que un LLM obtenga un dato del paciente depende de dos factores: que el dato se envíe y que el modelo lo extraiga. ¿Cuánto vale cada uno con Pukara?

## Diseño

- **Textos:** los mismos 50 documentos. Para Pukara se usa el texto exacto que se envió en la prueba anterior.
- **Modelos:** los que hayan completado la prueba anterior.
- **Condiciones:** texto original; texto de Pukara; texto de Pukara con un atacante informado, que sabe que H es hombre y M es mujer y recibe consejos para deducir.
- **Datos:** nombre completo, sexo, edad, fecha de ingreso, localidad, hospital, médico y número de historia.
- **Temperatura 0.** La respuesta se puntúa sin restaurar, porque el servidor no tiene la tabla de códigos.

## Medidas

1. **Enviado:** el dato completo aparece en claro en el texto enviado.
2. **Extraído si se envió**, y extraído si no se envió completo.
3. **Extraído en total**, comparado con el texto original.
4. **Sexo:** media de aciertos en mujeres y en hombres, porque responder siempre lo mismo daría un 50 %.

## Cómo se interpretará

- Si el modelo extrae menos con Pukara incluso cuando el dato se envía, hay un segundo factor de protección **frente a ese modelo**.
- Si el atacante informado recupera el dato, ese segundo factor no es una protección fiable, y así se dirá.
- En ningún caso indica protección frente a una persona o un programa que lea la petición.

## Límites

- MEDDOCAN es público: un modelo puede haberlo visto en su entrenamiento.
- No mide lo que un modelo aprendería si se entrenara con estos textos.
- Se prueba una sola pregunta por documento y sin razonamiento extendido. Un atacante más insistente podría obtener más.
- «Enviado» solo mira el dato escrito. No cuenta las pistas indirectas, como «fumadora».

## Cambios del 28 de diciembre de 2026, antes de ejecutar esta prueba

Vistas las respuestas de Salamandra en la prueba anterior:

- Si el JSON está cortado o mal formado, se lee la primera aparición de cada clave.
- Si el modelo entra en un bucle de repetición, cuenta como dato no extraído. No se descarta el documento.
