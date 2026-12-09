def ejecutar(payload, schema, validador):
    validador(payload, schema)
    return payload
