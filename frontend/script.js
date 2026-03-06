const API_URL = "http://127.0.0.1:8000";

// --- NAVEGACIÓN ---
function navegar(seccion) {
    const vResumen = document.getElementById("view-resumen");
    const vFuentes = document.getElementById("view-fuentes");
    const bResumen = document.getElementById("btn-resumen");
    const bFuentes = document.getElementById("btn-fuentes");

    if (seccion === 'resumen') {
        vResumen.classList.remove("hidden");
        vFuentes.classList.add("hidden");
        bResumen.className = "w-full text-left p-3 bg-blue-600 rounded-lg";
        bFuentes.className = "w-full text-left p-3 text-slate-400 hover:text-white";
    } else {
        vFuentes.classList.remove("hidden");
        vResumen.classList.add("hidden");
        bFuentes.className = "w-full text-left p-3 bg-blue-600 rounded-lg";
        bResumen.className = "w-full text-left p-3 text-slate-400 hover:text-white";
    }
}

// --- BUSCADOR ---
async function activarRadar() {
    const keyword = document.getElementById("input-keyword").value;
    const categoria = document.getElementById("select-iptc").value;
    if (!keyword) return alert("Escribe una palabra");

    try {
        const res = await fetch(`${API_URL}/alertas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nombre: "Manual", keyword, categoria })
        });
        const data = await res.json();

        // Mostrar sinónimos IA
        document.getElementById("area-sinonimos").classList.remove("hidden");
        document.getElementById("lista-sinonimos").innerHTML = data.terminos_ia.map(t => 
            `<span class="bg-purple-100 text-purple-700 px-2 py-1 rounded text-[10px] font-bold">${t}</span>`
        ).join("");

        renderNoticias(data.noticias_detectadas);
        document.getElementById("stat-noticias").innerText = data.noticias_detectadas.length;
    } catch (e) { alert("Error de conexión"); }
}

// --- AÑADIR FUENTES ---
async function añadirFuente() {
    const url = document.getElementById("input-nueva-fuente").value;
    if (!url.startsWith("http")) return alert("URL no válida");

    try {
        const res = await fetch(`${API_URL}/fuentes`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        if (res.ok) {
            alert("Fuente añadida con éxito");
            document.getElementById("stat-fuentes").innerText = parseInt(document.getElementById("stat-fuentes").innerText) + 1;
            document.getElementById("input-nueva-fuente").value = "";
        }
    } catch (e) { alert("Error al conectar"); }
}

function renderNoticias(noticias) {
    const cont = document.getElementById("lista-noticias");
    cont.innerHTML = noticias.length === 0 ? "No hay resultados." : "";
    noticias.forEach(n => {
        const d = document.createElement("div");
        d.className = "bg-white p-5 rounded-2xl shadow-sm border border-slate-100 border-l-4 border-l-blue-600";
        d.innerHTML = `<h4 class="font-bold text-slate-800">${n.titulo}</h4><p class="text-xs text-slate-500 my-2">${n.resumen}...</p><a href="${n.link}" target="_blank" class="text-blue-500 text-xs font-bold uppercase">Leer más</a>`;
        cont.appendChild(d);
    });
}