const API_URL = "http://127.0.0.1:8000";


// =========================
// LOGIN
// =========================
async function login() {
    const user = document.getElementById("login-user").value;
    const password = document.getElementById("login-password").value;
    const errorBox = document.getElementById("login-error");

    errorBox.classList.add("hidden");

    try {
        const res = await fetch(`${API_URL}/auth/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ user, password })
        });

        const data = await res.json();

        if (!res.ok || data.error) {
            mostrarError("Credenciales incorrectas");
            return;
        }

        // Guardar sesión
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("role", data.role);
        localStorage.setItem("user", user);

        iniciarApp();

    } catch (e) {
        mostrarError("Error de conexión con el servidor");
    }
}

function mostrarError(msg) {
    const errorBox = document.getElementById("login-error");
    errorBox.innerText = msg;
    errorBox.classList.remove("hidden");
}


// =========================
// LOGOUT
// =========================
function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    localStorage.removeItem("user");
    location.reload();
}


// =========================
// CONTROL DE ACCESO
// =========================
function iniciarApp() {
    const token = localStorage.getItem("token");

    if (!token) {
        document.getElementById("login-overlay").style.display = "flex";
        return;
    }

    // Ocultar login
    document.getElementById("login-overlay").style.display = "none";

    // Mostrar app
    document.getElementById("app").classList.remove("hidden");

    // Mostrar usuario
    const user = localStorage.getItem("user");
    const role = localStorage.getItem("role");

    const userInfo = document.getElementById("user-info");
    if (userInfo) {
        userInfo.innerText = `${user} (${role})`;
    }

    obtenerFuentes();
}


async function registro() {
    const user = document.getElementById("login-user").value.trim();
    const password = document.getElementById("login-password").value.trim();
    const emailInput = document.getElementById("register-email");
    const email = emailInput ? emailInput.value.trim() : "";

    // Validación básica
    if (!user || !password || !email) {
        mostrarError("Rellena usuario, contraseña y email");
        return;
    }

    // Validación email simple
    if (!email.includes("@")) {
        mostrarError("Email no válido");
        return;
    }
    try {
        const res = await fetch(`${API_URL}/auth/register`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ user, password, email: String(email)})
        });

        const data = await res.json();

        if (!res.ok) {
            mostrarError(data.detail || "Error al registrar");
        return;
        }

        // Mensaje
        mostrarError("Usuario creado. Ahora inicia sesión");
        document.getElementById("login-error").classList.remove("text-red-500");
        document.getElementById("login-error").classList.add("text-green-500");
        
    } catch (e) {
        mostrarError("Error de conexión");
    }
}

// --------Resetear contraseña---------
function mostrarReset() {
    // Oculta el campo contraseña login
    document.getElementById("login-password").style.display = "none";
    document.querySelector("button[onclick='login()']").style.display = "none";
    document.querySelector("button[onclick='registro()']").style.display = "none";
    document.querySelector("button[onclick='mostrarReset()']").style.display = "none";
    document.getElementById("reset-area").classList.remove("hidden");
}

async function confirmarReset() {
    const user = document.getElementById("login-user").value;
    const email = document.getElementById("register-email").value;
    const password = document.getElementById("new-password").value;

    if (!user || !email || !password) {
        mostrarError("Introduce usuario, email y nueva contraseña");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/reset-password`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ user:user, email:email, nueva_password: password })
        });

        const data = await res.json();

        if (data.error) {
            mostrarError(data.error);
            return;
        }

        mostrarError("Confirme el email para actualizar la contraseña");

    } catch (e) {
        mostrarError("Error de conexión");
    }
}

function volverLogin() {
    document.getElementById("login-password").style.display = "block";
    document.querySelector("button[onclick='login()']").style.display = "block";
    document.querySelector("button[onclick='registro()']").style.display = "block";
    document.querySelector("button[onclick='mostrarReset()']").style.display = "block";
    document.getElementById("reset-area").classList.add("hidden");
}


//fin resetear contraseña-----------------------




// --- NAVEGACIÓN ---
function navegar(seccion) {
    const vResumen = document.getElementById("view-resumen");
    const vFuentes = document.getElementById("view-fuentes");
    const vAlertas = document.getElementById("view-alertas");

    const bResumen = document.getElementById("btn-resumen");
    const bFuentes = document.getElementById("btn-fuentes");
    const bAlertas = document.getElementById("btn-alertas");

    // Ocultar todo
    vResumen.classList.add("hidden");
    vFuentes.classList.add("hidden");
    vAlertas.classList.add("hidden");

    // Reset botones
    bResumen.className = "w-full text-left p-3 text-slate-400 hover:text-white transition";
    bFuentes.className = "w-full text-left p-3 text-slate-400 hover:text-white transition";
    bAlertas.className = "w-full text-left p-3 text-slate-400 hover:text-white transition";

    // Mostrar seleccionado
    if (seccion === 'resumen') {
        vResumen.classList.remove("hidden");
        bResumen.className = "w-full text-left p-3 bg-blue-600 rounded-lg transition text-white";
    }

    if (seccion === 'fuentes') {
        vFuentes.classList.remove("hidden");
        bFuentes.className = "w-full text-left p-3 bg-blue-600 rounded-lg transition text-white";
        obtenerFuentes();
    }

    if (seccion === 'alertas') {
        vAlertas.classList.remove("hidden");
        bAlertas.className = "w-full text-left p-3 bg-blue-600 rounded-lg transition text-white";
        cargarAlertas();
    }
}

// --- GESTIÓN DE FUENTES ---
async function obtenerFuentes() {
    try {
        const res = await fetch(`${API_URL}/fuentes`);
        const data = await res.json();
        
        // Actualizamos contador superior
        document.getElementById("stat-fuentes").innerText = data.fuentes.length;
        
        // Dibujamos la tabla
        const tabla = document.getElementById("tabla-fuentes-body");
        if (tabla) {
            tabla.innerHTML = data.fuentes.map(f => `
                <tr class="hover:bg-slate-50 transition">
                    <td class="px-6 py-4"><span class="text-green-500 font-bold">● ACTIVE</span></td>
                    <td class="px-6 py-4 truncate max-w-md">${f.url}</td>
                </tr>
            `).join("");
        }
    } catch (e) { console.error("Error cargando fuentes:", e); }
}

async function añadirFuente() {
    const url = document.getElementById("input-nueva-fuente").value.trim();
    if (!url.startsWith("http")) { alert("URL no válida"); return; }

    try {
        const res = await fetch(`${API_URL}/fuentes`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        if (res.ok) { 
            alert("Fuente registrada correctamente");
            document.getElementById("input-nueva-fuente").value = "";
            obtenerFuentes(); // Refrescar la tabla tras añadir
        }
    } catch (e) { alert("Error al registrar"); }
}

// --- RADAR Y NOTICIAS ---
// (Mantenemos la lógica de activarRadar y renderNoticias con la corrección de undefined de antes)
async function activarRadar() {
    const keyword = document.getElementById("input-keyword").value;
    const categoria = document.getElementById("select-iptc").value;
    const user = localStorage.getItem("user");
    if (!keyword) return;

    try {
        const res = await fetch(`${API_URL}/alertas`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nombre: "Radar Manual", keyword, categoria, user})
        });
        const data = await res.json();

        // Mostrar botones de IA (haciendo clic se busca)
        document.getElementById("area-sinonimos").classList.remove("hidden");
        document.getElementById("lista-sinonimos").innerHTML = data.terminos_ia.map(t => 
            `<button onclick="buscarEstaPalabra('${t}')" class="bg-purple-100 text-purple-700 px-2 py-1 rounded text-[10px] font-bold border border-purple-200 hover:bg-purple-200">
                ${t}
            </button>`
        ).join("");

        renderNoticias(data.noticias_detectadas);
        document.getElementById("stat-noticias").innerText = data.noticias_detectadas.length;
    } catch (e) { console.error(e); }
}

function buscarEstaPalabra(p) {
    document.getElementById("input-keyword").value = p;
    activarRadar();
}

function renderNoticias(noticias) {
    const cont = document.getElementById("lista-noticias");
    if (!noticias || noticias.length === 0) {
        cont.innerHTML = `<p class="text-slate-400 italic">No se han encontrado resultados.</p>`;
        return;
    }
    cont.innerHTML = noticias.map(n => `
        <div class="bg-white p-5 rounded-2xl shadow-sm border-l-4 border-l-blue-600 mb-4">
            <h4 class="font-bold text-slate-800">${n.titulo || "Sin título"}</h4>
            <p class="text-xs text-slate-500 my-2">${n.resumen || "Sin descripción"}</p>
            <a href="${n.link || '#'}" target="_blank" class="text-blue-500 text-[10px] font-bold uppercase tracking-widest hover:underline">Leer Fuente →</a>
        </div>
    `).join("");
}


// --- Parte de cargar alertas ---

async function cargarAlertas() {
    try {
        const user = localStorage.getItem("user"); 

        const res = await fetch(`${API_URL}/alertas?user=${user}`); 

        const data = await res.json();

        const tabla = document.getElementById("tabla-alertas-body");

        tabla.innerHTML = data.alertas.map((a, index) => `
            <tr class="border-b hover:bg-slate-50">
                <td class="p-3">
                    <div class="font-semibold">${a[1]}</div>
                     <div class="text-xs text-gray-400">ID Alerta ${index + 1}</div>
                </td>
                <td class="p-3">${a[2]}</td>
                <td class="p-3 text-blue-600 font-bold">${a[3]}</td>
                <td class="p-3">
                    <button onclick="eliminarAlerta(${a[0]})" class="text-red-500 hover:text-red-700">
                        <i class="fa-solid fa-trash"></i>
                    </button>
                </td>
            </tr>
        `).join("");

    } catch (e) {
        console.error("Error cargando alertas:", e);
    }
}

async function eliminarAlerta(id) {
    await fetch(`${API_URL}/alertas/${id}`, {
        method: "DELETE"
    });

    cargarAlertas();
}


//Parte de añadir alertas manualmente
function abrirModal() {
    document.getElementById("modal-alerta").classList.remove("hidden");
}

function cerrarModal() {
    document.getElementById("modal-alerta").classList.add("hidden");
}


async function crearAlertaDesdeModal() {
    const nombre = document.getElementById("modal-nombre").value;
    const keyword = document.getElementById("modal-keyword").value;
    const categoria = document.getElementById("modal-categoria").value;
    const user = localStorage.getItem("user");

    if (!nombre || !keyword) {
        alert("Completa todos los campos");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/alertas`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                nombre,
                keyword,
                categoria,
                user
            })
        });

        const data = await res.json();

        if (data.error) {
            alert(data.error);
            return;
        }

        cerrarModal();
        cargarAlertas(); // refresca tabla

    } catch (e) {
        alert("Error al crear alerta");
    }
}

// Carga inicial al abrir la web
window.onload = iniciarApp;