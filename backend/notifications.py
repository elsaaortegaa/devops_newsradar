import datetime

def enviar_notificacion_simulada(alerta_nombre, n_noticias):
    #  enviar una notificación con los resultados al usuario
    fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    asunto = f"ALERTA NEWSRADAR: {alerta_nombre}"
    cuerpo = f"Se han detectado {n_noticias} nuevas noticias clasificadas."
    
    # aquí iría código para enviar un Email
    print(f"--- NOTIFICACIÓN ENVIADA ---")
    print(f"Asunto: {asunto}")
    print(f"Cuerpo: {cuerpo}")
    print(f"---------------------------")
    return True