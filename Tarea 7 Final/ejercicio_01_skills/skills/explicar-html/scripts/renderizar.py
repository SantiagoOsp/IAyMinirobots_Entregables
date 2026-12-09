from html import escape
import json
def ejecutar(explicacion, artefactos):
    e = lambda x: escape(str(x))
    secciones = '<h2>Resumen</h2><p>' + e(explicacion['resumen']) + '</p>'
    for campo in ['decisiones', 'limitaciones']:
        secciones += '<h2>' + e(campo.title()) + '</h2><ul>'
        secciones += ''.join('<li>' + e(x) + '</li>' for x in explicacion[campo]) + '</ul>'
    for nombre, valor in artefactos.items():
        texto = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False, indent=2)
        secciones += '<h2>' + e(nombre) + '</h2><pre>' + e(texto) + '</pre>'
    return '<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Informe del flujo de skills</title><style>body{font:16px/1.6 system-ui;margin:40px auto;max-width:1000px;padding:0 24px;color:#172b4d}h1,h2{color:#075985}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f5f9;padding:20px;border-radius:10px}li{margin-bottom:8px}</style></head><body><h1>Flujo industrial de cuatro skills</h1>' + secciones + '</body></html>'
