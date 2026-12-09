---
name: implementar-probar
description: "Skill académica para implementar-probar."
---

# implementar-probar

Implementa el contrato acordado del ticket, sin rediseñar su alcance.
1. Devuelve un módulo Python y pruebas unittest en dos cadenas, sin cercas Markdown.
2. Para este caso usa evaluar_temperatura(temp_c, limite_c=80), sin efectos secundarios.
3. Rechaza entradas inválidas con ValueError, incluso bool, NaN e infinitos.
4. Las pruebas importan from implementacion import evaluar_temperatura.
5. Incluye casos normales, igualdad del umbral, umbral alternativo y entradas inválidas.
6. No afirmes que las pruebas pasaron: el ejecutor debe ejecutarlas y registrar su salida.
Entrada: ticket y requerimientos validados.
Salida: codigo_python, pruebas_python y explicacion.
Recursos: resources/ejemplo.md y resources/pruebas_aceptacion.py.
Validación: scripts/validar.py; compilación y pruebas externas tras revisión del código.
