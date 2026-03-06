const API_URL = "http://127.0.0.1:8000";

// --- i18n: DICCIONARIO DE IDIOMAS ---
const traducciones = {
    es: {
        nav_resumen: "Resumen",
        nav_fuentes: "Fuentes RSS",
        panel_titulo: "Panel de Control",
        fecha: "07 de Marzo, 2026",
        stat_noticias: "Noticias Detectadas",
        stat_fuentes: "Fuentes Activas",
        stat_estado: "Estado",
        busqueda_titulo: "Buscador IA",
        ia_sugerencia: "IA ha expandido tu búsqueda:",
        btn_radar: "Activar Radar",
        resultados_titulo: "Resultados del Radar",
        radar_espera: "El radar está en espera...",
        fuentes_titulo: "Gestión de Canales RSS",
        add_fuente: "Añadir Fuente",
        btn_registrar: "Registrar Canal",
        th_estado: "Estado",
        placeholder_keyword: "Palabra clave...",
        msg_fuente_ok: "Fuente registrada con éxito",
        msg_error_con: "Error de conexión con el servidor"
    },
    en: {
        nav_resumen: "Dashboard",
        nav_fuentes: "RSS Sources",
        panel_titulo: "Control Panel",
        fecha: "March 07, 2026",
        stat_noticias: "Detected News",
        stat_fuentes: "Active Sources",
        stat_estado: "Status",
        busqueda_titulo: "AI Search Engine",
        ia_sugerencia: "AI has expanded your search:",
        btn_radar: "Start Radar",
        resultados_titulo: "Radar Results",
        radar_espera: "Radar is on standby...",
        fuentes_titulo: "RSS Channel Management",
        add_fuente: "Add Source",
        btn_registrar: "Register Channel",
        th_estado: "Status",
        placeholder_keyword: "Keyword...",
        msg_fuente_ok: "Source registered successfully",
        msg_error_con: "Server connection error"
    }
};

let idiomaActual = 'es';

function cambiarIdioma(lang) {
    idiomaActual = lang;
    const textos = traducciones[lang];
    document.querySelectorAll('[data-key]').forEach(elem => {
        const key = elem.getAttribute('data-key');
        if (textos[key]) elem.innerText = textos[key];
    });
    document.getElementById("input-keyword").placeholder = textos.placeholder_keyword;
}

// --- NAVEGACIÓN ---
function navegar(seccion) {
    const vResumen = document.getElementById("view-resumen");
    const vFuentes = document.getElementById("view-fuentes");
    const bResumen = document.getElementById("btn-resumen");
    const bFuentes = document.getElementById("btn-fuentes");

    if (seccion === 'resumen') {
        vResumen.classList.remove("hidden");
        vFuentes.classList.add("hidden");
        bResumen.className = "w-full text-left p-3 bg-blue-600 rounded-lg transition";
        bFuentes.className = "w-full text-left p-3 text-slate-400 hover:text-white transition";
    } else {
        vFuentes.classList.remove("hidden");
        vResumen.classList.add("hidden");
        bFuentes.className = "w-full text-left p-3 bg-blue-600 rounded-lg transition";
        bResumen.className = "w-full text-left p-3 text-slate-400 hover:text-white transition";
        obtenerFuentes();
    }
}

// --- LOGICA DEL RADAR Y FUENTES ---
async function obtenerFuentes() {
    try {
        const res = await fetch(`${API_URL}/fuentes`);
        const data = await res.json();
        const tabla = document.getElementById("tabla-fuentes-body");
        tabla.innerHTML = data.fuentes.map(f => `<tr><td class="px-6 py-4 text-green-500 font-bold">● ACTIVE</td><td class="px-6 py-4 font-mono">${f}</td></tr>`).join("");
        document.getElementById("stat-fuentes").innerText = data.fuentes.length;
    } catch (e) { console.error(e); }
}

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
            alert(traducciones[idiomaActual].msg_fuente_ok); 
            document.getElementById("input-nueva-fuente").value = "";
            obtenerFuentes(); 
        }
    } catch (e) { alert(traducciones[idiomaActual].msg_error_con); }
}

async function activarRadar() {
    const keyword = document.getElementById("input-keyword").value;
    const categoria = document.getElementById("select-iptc").value;
    if (!keyword) return;

    try {
        const res = await fetch(`${API_URL}/alertas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nombre: "Manual", keyword, categoria })
        });
        const data = await res.json();

        // Mostrar sugerencias IA
        document.getElementById("area-sinonimos").classList.remove("hidden");
        document.getElementById("lista-sinonimos").innerHTML = data.terminos_ia.map(t => 
            `<span class="bg-purple-100 text-purple-700 px-2 py-1 rounded text-[10px] font-bold border border-purple-200 animate-pulse">${t}</span>`
        ).join("");

        renderNoticias(data.noticias_detectadas);
        document.getElementById("stat-noticias").innerText = data.noticias_detectadas.length;
    } catch (e) { alert(traducciones[idiomaActual].msg_error_con); }
}

function renderNoticias(noticias) {
    const cont = document.getElementById("lista-noticias");
    if (noticias.length === 0) {
        cont.innerHTML = `<p class="text-slate-400 italic">${traducciones[idiomaActual].no_resultados}</p>`;
        return;
    }
    cont.innerHTML = noticias.map(n => `
        <div class="bg-white p-5 rounded-2xl shadow-sm border-l-4 border-l-blue-600 transition hover:shadow-md">
            <h4 class="font-bold text-slate-800">${n.titulo}</h4>
            <p class="text-xs text-slate-500 my-2">${n.resumen}...</p>
            <a href="${n.link}" target="_blank" class="text-blue-500 text-[10px] font-black uppercase tracking-widest hover:underline">Read Source →</a>
        </div>
    `).join("");
}

// Carga inicial
window.onload = obtenerFuentes;