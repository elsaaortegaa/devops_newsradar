# devops_uc3m

pip install mkdocs mkdocs-material
pip install requests

python -m mkdocs serve

cd backend
pip install -r requirements.txt


# 1. ejecutar PRIMERO el backend
cd backend
python -m uvicorn main:app --reload

# comandos docker
docker compose down --volumes # Detiene y elimina los contenedores y volúmenes (incluida la DB)
docker compose up --build  # Reconstruye las imágenes y levanta los servicios en segundo plano

# acceder al html con el htpps del comando


INSTALAR DOCKER DESKPOT https://docs.docker.com/desktop/setup/install/windows-install/
lanzar DOCKER en CMD!!! --> docker compose up --build


# POR QUE HEMOS COGIDO SQLite????
Hemos seleccionado SQLite como motor de gestión de datos. A diferencia de las listas en memoria, SQLite ofrece persistencia real de los datos. Lo hemos elegido frente a MongoDB o ElasticSearch porque no requiere un servidor externo (es un archivo ligero dentro del contenedor), lo que garantiza la portabilidad del proyecto en Docker y minimiza el consumo de recursos, manteniendo la compatibilidad total con el estándar SQL



## EJEMPLOS DE ALERTAS


1. El Test de "Éxito Seguro" (Política/Actualidad)
Nombre de la alerta: Seguimiento Nacional

Palabra clave (Descriptor): España

Categoría: Política

Resultado esperado: Te saldrán muchísimas noticias porque es la palabra más común en los RSS de RTVE y El País. Verás cómo se llena el Dashboard de tarjetas.

2. El Test de Tecnología (Muy visual)
Nombre de la alerta: Radar Tecnológico

Palabra clave (Descriptor): IA (o Google)

Categoría: Ciencia y Tecnología

Resultado esperado: Al ser un término corto y muy usado hoy en día, el motor de búsqueda (rss_engine.py) clasificará estas noticias bajo tu categoría elegida.

3. El Test de Economía
Nombre de la alerta: Monitor de Vivienda

Palabra clave (Descriptor): Vivienda

Categoría: Economía, negocios y finanzas

Resultado esperado: Es un tema recurrente. Te servirá para demostrar que el sistema filtra por temas específicos.