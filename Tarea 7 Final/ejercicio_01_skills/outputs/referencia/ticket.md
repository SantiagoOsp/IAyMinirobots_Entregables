# Clasificar temperatura del motor

Aplicar un umbral configurable sin efectos secundarios

## Alcance

- Función Python, validación de entrada y pruebas

## Fuera Alcance

- PLC, lectura de sensores, alarmas físicas y certificación del umbral

## Riesgos

- Tratar bool como int

- Usar > en lugar de >=

- No rechazar NaN

## Criterios de aceptación

- [RF-01] Crear evaluar_temperatura(temp_c, limite_c=80).

- [RF-02] Aceptar únicamente int o float finitos en ambos argumentos; rechazar bool y otros tipos con ValueError.

- [RF-03] Si temp_c es mayor o igual a limite_c, estado debe ser ALERTA; si es menor, NORMAL.

- [RF-04] Retornar exactamente un diccionario con estado y temperatura_c, conservando el valor de temp_c.

- [RF-05] Permitir un limite_c configurable, incluyendo valores negativos finitos.

- [RF-06] La función no debe acceder a red, archivos, hardware ni imprimir mensajes.