def ejecutar(ticket):
    partes = ['# ' + ticket['titulo'], ticket['objetivo']]
    for campo in ['alcance', 'fuera_alcance', 'riesgos']:
        partes += ['## ' + campo.replace('_', ' ').title()]
        partes += ['- ' + item for item in ticket[campo]]
    partes += ['## Criterios de aceptación']
    partes += ['- [' + c['requerimiento_id'] + '] ' + c['criterio'] for c in ticket['criterios']]
    return '\n\n'.join(partes)
