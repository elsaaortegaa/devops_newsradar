import datetime
from database import guardar_notificacion_db

def enviar_notificacion_simulada(alerta_nombre, n_noticias, usuario="gestor"):
    asunto = f"ALERTA NEWSRADAR: {alerta_nombre}"
    cuerpo = f"Se han detectado {n_noticias} nuevas noticias clasificadas."
    
    print(f"--- NOTIFICACIÓN ENVIADA ---")
    print(f"Destinatario: {usuario}")
    print(f"Asunto: {asunto}")
    print(f"Cuerpo: {cuerpo}")
    print(f"---------------------------")

    guardar_notificacion_db(usuario, asunto, cuerpo)

    return True