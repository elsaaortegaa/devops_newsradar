// Al estar el frontend servido por el mismo backend (app.mount), la URL es relativa
//const API_URL = ""; 
const API_URL = "http://127.0.0.1:8000";

// Función para que no de error el HTML al salir del cuadro de texto
function pedirRecomendaciones() {
    console.log("Sugerencias IPTC activadas (Objetivo 1)");
    // Aquí podrías añadir lógica para sugerir sinónimos en el futuro
}

async function activarAlertaCompleta() {
    // 1. Verificación visual para saber que el botón funciona
    console.log("¡Botón pulsado! Iniciando búsqueda...");
    
    const nombre = document.getElementById("input-nombre-alerta").value;
    const keyword = document.getElementById("input-keyword").value;
    const categoria = document.getElementById("select-iptc").value;

    if (!nombre || !keyword) {
        alert("Por favor Inés, rellena el nombre y la palabra clave.");
        return;
    }

    const alertaData = {
        nombre: nombre,
        keyword: keyword,
        categoria: categoria
    };

    try {
        // 2. Llamada al backend
        const res = await fetch(`${API_URL}/alertas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(alertaData)
        });

        if (!res.ok) throw new Error("Error en el servidor");

        const data = await res.json();
        
        // 3. Respuesta visual
        alert("Radar activado. Noticias encontradas: " + data.noticias_detectadas.length);
        
        dibujarNoticias(data.noticias_detectadas);
        actualizarContadores(data.noticias_detectadas.length);
        
    } catch (err) {
        console.error("Error detallado:", err);
        alert("Error: El Dashboard no pudo hablar con el Backend. Revisa la terminal.");
    }
}

function dibujarNoticias(noticias) {
    const contenedor = document.getElementById("lista-noticias");
    contenedor.innerHTML = ""; 

    if (noticias.length === 0) {
        contenedor.innerHTML = `
            <div class="text-center py-12 bg-white rounded-2xl border-2 border-dashed border-slate-200 text-slate-400">
                No se encontraron noticias con esa palabra hoy. Prueba con 'España' o 'Madrid'.
            </div>`;
        return;
    }

    noticias.forEach(n => {
        contenedor.innerHTML += `
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-100 border-l-4 border-l-blue-600 transition hover:shadow-md">
                <div class="flex justify-between items-start mb-2">
                    <h4 class="font-bold text-slate-800 text-lg">${n.titulo}</h4>
                    <span class="text-xs font-bold px-2 py-1 bg-blue-50 text-blue-600 rounded-full">${n.categoria}</span>
                </div>
                <p class="text-sm text-slate-600 mb-4">${n.resumen}...</p>
                <a href="${n.link}" target="_blank" class="text-blue-600 text-sm font-bold hover:underline">
                    <i class="fa-solid fa-arrow-up-right-from-square mr-1"></i> Leer noticia completa
                </a>
            </div>
        `;
    });
}

function actualizarContadores(num) {
    document.getElementById("stat-noticias").innerText = num;
    document.getElementById("stat-alertas").innerText = "1";
    document.getElementById("stat-fuentes").innerText = "2";
}