import math

def evaluar_temperatura(temp_c, limite_c=80):
    for valor in (temp_c, limite_c):
        if type(valor) not in (int, float):
            raise ValueError('Se requiere int o float, excluyendo bool')
        if isinstance(valor, float) and not math.isfinite(valor):
            raise ValueError('Se requiere un valor finito')
    return {'estado': 'ALERTA' if temp_c >= limite_c else 'NORMAL',
            'temperatura_c': temp_c}
