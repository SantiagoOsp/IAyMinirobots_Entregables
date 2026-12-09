---
name: documentar-ticket
description: "Skill académica para documentar-ticket."
---

# documentar-ticket

Documenta una unidad de trabajo implementable usando los requerimientos recibidos.
1. Define título, objetivo, alcance y fuera de alcance.
2. Formula al menos un criterio observable por ID de requerimiento.
3. Conserva IDs exactos y no añadas requisitos atribuidos al documento.
4. Identifica riesgos técnicos. Si hay preguntas bloqueantes, no declares el ticket listo.
Entrada: JSON validado con requerimientos.
Salida: JSON de ticket; scripts/renderizar.py genera su Markdown.
Validación: scripts/validar.py y cobertura de IDs por el ejecutor.
Ejemplo: resources/ejemplo.md.
