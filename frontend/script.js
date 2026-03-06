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
        obtenerFuentes();
    }
}

// --- API FUENTES ---
async function obtenerFuentes() {
    const res = await fetch(`${API_URL}/fuentes`);
    const data = await res.json();
    const tabla = document.getElementById("tabla-fuentes-body");
    tabla.innerHTML = data.fuentes.map(f => `<tr><td class="px-6 py-4 text-green-500">● ACTIVO</td><td class="px-6 py-4 font-mono">${f}</td></tr>`).join("");
    document.getElementById("stat-fuentes").innerText = data.fuentes.length;
}

async function añadirFuente() {
    const url = document.getElementById("input-nueva-fuente").value;
    if (!url.startsWith("http")) return alert("URL no válida");
    const res = await fetch(`${API_URL}/fuentes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
    });
    if (res.ok) { alert("Fuente añadida"); obtenerFuentes(); }
}

// --- API RADAR ---
async function activarRadar() {
    const keyword = document.getElementById("input-keyword").value;
    const categoria = document.getElementById("select-iptc").value;
    if (!keyword) return;

    const res = await fetch(`${API_URL}/alertas`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ nombre: "Manual", keyword, categoria })
    });
    const data = await res.json();

    // Mostrar IA
    document.getElementById("area-sinonimos").classList.remove("hidden");
    document.getElementById("lista-sinonimos").innerHTML = data.terminos_ia.map(t => `<span class="bg-purple-100 text-purple-700 px-2 py-1 rounded font-bold">${t}</span>`).join("");

    renderNoticias(data.noticias_detectadas);
    document.getElementById("stat-noticias").innerText = data.noticias_detectadas.length;
}

function renderNoticias(noticias) {
    const cont = document.getElementById("lista-noticias");
    cont.innerHTML = noticias.map(n => `
        <div class="bg-white p-5 rounded-2xl shadow-sm border-l-4 border-l-blue-600">
            <h4 class="font-bold">${n.titulo}</h4>
            <p class="text-xs text-slate-500 my-2">${n.resumen}...</p>
            <a href="${n.link}" target="_blank" class="text-blue-500 text-[10px] font-bold uppercase tracking-widest">Leer más</a>
        </div>
    `).join("");
}

// Carga inicial
window.onload = obtenerFuentes;