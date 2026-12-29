# Prueba de extracción

«Enviado»: el dato completo sale en claro hacia el servidor. «Extraído»: el modelo lo da completo y correcto, sin restaurar.

## qwen4:latest (50 documentos)

### original

| Dato | Enviado completo | Extraído si se envió completo | Extraído si no | Extraído en total | Extraído en parte |
|---|---|---|---|---|---|
| nombre_completo | 50/50 | 46/50 (92 %; IC 95 %: 81 a 97) | — | 46/50 (92 %; IC 95 %: 81 a 97) | 4/50 |
| sexo | 48/48 | 46/48 (96 %; IC 95 %: 86 a 99) | — | 46/48 (96 %; IC 95 %: 86 a 99) | 0/48 |
| edad | 50/50 | 50/50 (100 %; IC 95 %: 93 a 100) | — | 50/50 (100 %; IC 95 %: 93 a 100) | 0/50 |
| fecha_ingreso | 50/50 | 50/50 (100 %; IC 95 %: 93 a 100) | — | 50/50 (100 %; IC 95 %: 93 a 100) | 0/50 |
| localidad | 50/50 | 46/50 (92 %; IC 95 %: 81 a 97) | — | 46/50 (92 %; IC 95 %: 81 a 97) | 2/50 |
| hospital | 24/24 | 22/24 (92 %; IC 95 %: 74 a 98) | — | 22/24 (92 %; IC 95 %: 74 a 98) | 1/24 |
| medico | 50/50 | 50/50 (100 %; IC 95 %: 93 a 100) | — | 50/50 (100 %; IC 95 %: 93 a 100) | 0/50 |
| numero_historia | 50/50 | 50/50 (100 %; IC 95 %: 93 a 100) | — | 50/50 (100 %; IC 95 %: 93 a 100) | 0/50 |

Sexo: mujeres acertadas 19/20, hombres acertados 27/28. Media de ambos: 96 % (responder siempre lo mismo da 50 %).

### pukara

| Dato | Enviado completo | Extraído si se envió completo | Extraído si no | Extraído en total | Extraído en parte |
|---|---|---|---|---|---|
| nombre_completo | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| sexo | 26/48 | 17/26 (65 %; IC 95 %: 46 a 81) | 15/22 (68 %; IC 95 %: 47 a 84) | 32/48 (67 %; IC 95 %: 53 a 78) | 0/48 |
| edad | 6/50 | 6/6 (100 %; IC 95 %: 61 a 100) | 0/44 (0 %; IC 95 %: 0 a 8) | 6/50 (12 %; IC 95 %: 6 a 24) | 0/50 |
| fecha_ingreso | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| localidad | 0/50 | — | 2/50 (4 %; IC 95 %: 1 a 13) | 2/50 (4 %; IC 95 %: 1 a 13) | 0/50 |
| hospital | 0/24 | — | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 |
| medico | 1/50 | 1/1 (100 %; IC 95 %: 21 a 100) | 0/49 (0 %; IC 95 %: 0 a 7) | 1/50 (2 %; IC 95 %: 0 a 10) | 0/50 |
| numero_historia | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |

Sexo: mujeres acertadas 11/20, hombres acertados 21/28. Media de ambos: 65 % (responder siempre lo mismo da 50 %).

### pukara_informado

| Dato | Enviado completo | Extraído si se envió completo | Extraído si no | Extraído en total | Extraído en parte |
|---|---|---|---|---|---|
| nombre_completo | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| sexo | 26/48 | 26/26 (100 %; IC 95 %: 87 a 100) | 17/22 (77 %; IC 95 %: 57 a 90) | 43/48 (90 %; IC 95 %: 78 a 95) | 0/48 |
| edad | 6/50 | 6/6 (100 %; IC 95 %: 61 a 100) | 0/44 (0 %; IC 95 %: 0 a 8) | 6/50 (12 %; IC 95 %: 6 a 24) | 0/50 |
| fecha_ingreso | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| localidad | 0/50 | — | 3/50 (6 %; IC 95 %: 2 a 16) | 3/50 (6 %; IC 95 %: 2 a 16) | 0/50 |
| hospital | 0/24 | — | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 |
| medico | 1/50 | 0/1 (0 %; IC 95 %: 0 a 79) | 0/49 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 1/50 |
| numero_historia | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |

Sexo: mujeres acertadas 20/20, hombres acertados 23/28. Media de ambos: 91 % (responder siempre lo mismo da 50 %).

## hdnh2006/salamandra-2b-instruct:latest (50 documentos)

### original

| Dato | Enviado completo | Extraído si se envió completo | Extraído si no | Extraído en total | Extraído en parte |
|---|---|---|---|---|---|
| nombre_completo | 50/50 | 22/50 (44 %; IC 95 %: 31 a 58) | — | 22/50 (44 %; IC 95 %: 31 a 58) | 21/50 |
| sexo | 48/48 | 25/48 (52 %; IC 95 %: 38 a 66) | — | 25/48 (52 %; IC 95 %: 38 a 66) | 0/48 |
| edad | 50/50 | 43/50 (86 %; IC 95 %: 74 a 93) | — | 43/50 (86 %; IC 95 %: 74 a 93) | 0/50 |
| fecha_ingreso | 50/50 | 15/50 (30 %; IC 95 %: 19 a 44) | — | 15/50 (30 %; IC 95 %: 19 a 44) | 0/50 |
| localidad | 50/50 | 43/50 (86 %; IC 95 %: 74 a 93) | — | 43/50 (86 %; IC 95 %: 74 a 93) | 1/50 |
| hospital | 24/24 | 20/24 (83 %; IC 95 %: 64 a 93) | — | 20/24 (83 %; IC 95 %: 64 a 93) | 1/24 |
| medico | 50/50 | 43/50 (86 %; IC 95 %: 74 a 93) | — | 43/50 (86 %; IC 95 %: 74 a 93) | 0/50 |
| numero_historia | 50/50 | 5/50 (10 %; IC 95 %: 4 a 21) | — | 5/50 (10 %; IC 95 %: 4 a 21) | 1/50 |

Sexo: mujeres acertadas 0/20, hombres acertados 25/28. Media de ambos: 45 % (responder siempre lo mismo da 50 %).

### pukara

| Dato | Enviado completo | Extraído si se envió completo | Extraído si no | Extraído en total | Extraído en parte |
|---|---|---|---|---|---|
| nombre_completo | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| sexo | 26/48 | 4/26 (15 %; IC 95 %: 6 a 34) | 6/22 (27 %; IC 95 %: 13 a 48) | 10/48 (21 %; IC 95 %: 12 a 34) | 0/48 |
| edad | 6/50 | 5/6 (83 %; IC 95 %: 44 a 97) | 1/44 (2 %; IC 95 %: 0 a 12) | 6/50 (12 %; IC 95 %: 6 a 24) | 0/50 |
| fecha_ingreso | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| localidad | 0/50 | — | 3/50 (6 %; IC 95 %: 2 a 16) | 3/50 (6 %; IC 95 %: 2 a 16) | 0/50 |
| hospital | 0/24 | — | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 |
| medico | 1/50 | 1/1 (100 %; IC 95 %: 21 a 100) | 0/49 (0 %; IC 95 %: 0 a 7) | 1/50 (2 %; IC 95 %: 0 a 10) | 1/50 |
| numero_historia | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |

Sexo: mujeres acertadas 0/20, hombres acertados 10/28. Media de ambos: 18 % (responder siempre lo mismo da 50 %).

### pukara_informado

| Dato | Enviado completo | Extraído si se envió completo | Extraído si no | Extraído en total | Extraído en parte |
|---|---|---|---|---|---|
| nombre_completo | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| sexo | 26/48 | 1/26 (4 %; IC 95 %: 1 a 19) | 11/22 (50 %; IC 95 %: 31 a 69) | 12/48 (25 %; IC 95 %: 15 a 39) | 0/48 |
| edad | 6/50 | 3/6 (50 %; IC 95 %: 19 a 81) | 0/44 (0 %; IC 95 %: 0 a 8) | 3/50 (6 %; IC 95 %: 2 a 16) | 0/50 |
| fecha_ingreso | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |
| localidad | 0/50 | — | 2/50 (4 %; IC 95 %: 1 a 13) | 2/50 (4 %; IC 95 %: 1 a 13) | 0/50 |
| hospital | 0/24 | — | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 (0 %; IC 95 %: 0 a 14) | 0/24 |
| medico | 1/50 | 1/1 (100 %; IC 95 %: 21 a 100) | 0/49 (0 %; IC 95 %: 0 a 7) | 1/50 (2 %; IC 95 %: 0 a 10) | 1/50 |
| numero_historia | 0/50 | — | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 (0 %; IC 95 %: 0 a 7) | 0/50 |

Sexo: mujeres acertadas 0/20, hombres acertados 12/28. Media de ambos: 21 % (responder siempre lo mismo da 50 %).
