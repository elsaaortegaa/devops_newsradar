"""
Worker desacoplado – NewsRadar
==============================
Proceso independiente que monitoriza alertas de forma continua
ejecutando el motor RSS en intervalos definidos por cron.

Migrado y adaptado desde devops_uc3m/backend/worker.py.
En producción se recomienda sustituir este bucle por un scheduler
(APScheduler, Celery + Beat, o similar).
"""

from __future__ import annotations

import time

from rss_engine import FUENTES_DEFAULT, procesar_rss_y_clasificar


def iniciar_worker(intervalo_segundos: int = 300) -> None:
    """
    Bucle principal del worker.

    Args:
        intervalo_segundos: Tiempo de espera entre ciclos de extracción (default: 5 min).
    """
    print(
        f"[worker] Iniciando Worker Desacoplado NEWSRADAR (intervalo={intervalo_segundos}s)..."
    )

    while True:
        try:
            print("[worker] Iniciando ciclo de extracción RSS...")
            # Procesamos cada fuente RSS con una keyword genérica de prueba.
            # En producción este loop itereará sobre las alertas activas
            # leyéndolas desde el store compartido.
            noticias, _ = procesar_rss_y_clasificar(
                keyword="noticias",
                categoria="General",
                fuentes=list(FUENTES_DEFAULT.keys())[:3],  # solo 3 fuentes en modo demo
            )
            print(f"[worker] Ciclo finalizado. Noticias encontradas: {len(noticias)}")
        except Exception as exc:
            print(f"[worker] Error en ciclo: {exc}")

        print(f"[worker] Durmiendo {intervalo_segundos}s...")
        time.sleep(intervalo_segundos)


if __name__ == "__main__":
    iniciar_worker()
