---
name: explicar-html
description: "Skill académica para explicar-html."
---

# explicar-html

Explica los artefactos recibidos con detalle y sin inventar resultados.
1. Resume el problema, la solución y las decisiones sobre validación y límites.
2. Explica la relación entre requerimientos, criterios y pruebas.
3. Distingue pruebas ejecutadas de propuestas y de no ejecutadas.
4. Declara limitaciones: caso didáctico, sin hardware y sin certificación operativa.
5. Devuelve resumen, decisiones y limitaciones como JSON. El script genera un HTML
   autocontenido con estos textos, código, ticket, evidencias y resultados exactos.
Entrada: artefactos y resultados de ejecución.
Salida final: explicacion.html mediante scripts/renderizar.py.
Validación: scripts/validar.py y revisión del HTML. Todo texto externo se escapa.
Ejemplo: resources/ejemplo.md.
