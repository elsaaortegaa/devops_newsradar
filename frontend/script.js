const API_URL = "http://127.0.0.1:8000";

// --- 1. INICIO Y GESTIÓN DE SESIÓN ---
document.addEventListener("DOMContentLoaded", () => {
    const token = localStorage.getItem("token");
    if (token) {
        iniciarApp();
    }
    actualizarFecha();
});

function iniciarApp() {
    document.getElementById("login-overlay").style.display = "none";
    document.getElementById("app").style.display = "flex";
    
    const nombre = localStorage.getItem("nombre") || localStorage.getItem("user");
    const userNameEl = document.getElementById("header-user-name");
    if (userNameEl) {
        userNameEl.innerText = nombre;
    }

    cargarDatosPerfil();
    cargarCategoriasDinamicas(); // Cargar categorías dinámicamente al iniciar la app
    actualizarStats();
    navegar('dashboard');
}

function logout() {
    localStorage.clear();
    window.location.reload();
}

// --- 2. AUTENTICACIÓN Y REGISTRO ---
async function login() {
    const user = document.getElementById("login-user").value;
    const pass = document.getElementById("login-password").value;

    if (!user || !pass) {
        mostrarError("Completa todos los campos");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user: user, password: pass })
        });
        const data = await res.json();

        if (res.ok && !data.error) {
            localStorage.setItem("token", data.access_token || "dummy-token");
            localStorage.setItem("user", user);
            localStorage.setItem("nombre", data.nombre || user);
            localStorage.setItem("role", data.role || "gestor");
            iniciarApp();
        } else {
            mostrarError(data.error || "Credenciales incorrectas");
        }
    } catch (e) { 
        mostrarError("Servidor no disponible"); 
    }
}

async function register() {
    const user = document.getElementById("register-user").value;
    const pass = document.getElementById("register-password").value;
    const email = document.getElementById("register-email").value;
    const nombre = document.getElementById("register-nombre").value;
    const apellidos = document.getElementById("register-apellidos").value;
    const org = document.getElementById("register-org").value;

    if (!user || !pass || !email) {
        mostrarError("Completa los campos obligatorios (usuario, email, contraseña)");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ 
                user: user, 
                password: pass, 
                email: email,
                rol: "gestor",
                nombre: nombre,
                apellidos: apellidos,
                organizacion: org
            })
        });
        
        if (res.ok) {
            alert("Registro completado. Ya puedes iniciar sesión.");
            toggleAuth(false);
            document.getElementById("register-user").value = "";
            document.getElementById("register-password").value = "";
            document.getElementById("register-email").value = "";
            document.getElementById("register-nombre").value = "";
            document.getElementById("register-apellidos").value = "";
            document.getElementById("register-org").value = "";
            const errorEl = document.getElementById("auth-error");
            if (errorEl) errorEl.classList.add("hidden");
        } else {
            const data = await res.json();
            mostrarError(data.detail || "Error en el registro");
        }
    } catch (e) { 
        mostrarError("Error de servidor"); 
    }
}

async function confirmarReset() {
<<<<<<< HEAD
    const user = document.getElementById("login-user").value;
    const email = document.getElementById("register-email").value;
    const password = document.getElementById("new-password").value;

    if (!user || !email || !password) {
        mostrarError("Introduce usuario, email y nueva contraseña");
=======
    const user = document.getElementById("reset-user").value;
    const pass = document.getElementById("reset-new-password").value;

    if (!user || !pass) {
        alert("Completa todos los campos");
>>>>>>> conexion
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/reset-password`, {
            method: "POST",
<<<<<<< HEAD
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ user:user, email:email, nueva_password: password })
=======
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user: user, password: pass })
>>>>>>> conexion
        });
        
        if (res.ok) {
            alert("Contraseña actualizada con éxito");
            toggleModal('modal-reset');
            document.getElementById("reset-user").value = "";
            document.getElementById("reset-new-password").value = "";
        } else {
            const data = await res.json();
            alert(data.detail || "No se pudo actualizar: Usuario no encontrado");
        }
<<<<<<< HEAD

        mostrarError("Confirme el email para actualizar la contraseña");

    } catch (e) {
        mostrarError("Error de conexión");
=======
    } catch (e) { 
        alert("Error de conexión"); 
>>>>>>> conexion
    }
}

function mostrarReset() {
    toggleModal('modal-reset');
}

// --- 3. DASHBOARD Y ESTADÍSTICAS ---
async function actualizarStats() {
    try {
        const res = await fetch(`${API_URL}/stats`);
        const data = await res.json();
        const fuentesEl = document.getElementById("stat-fuentes");
        const noticiasEl = document.getElementById("stat-noticias");
        const alertasEl = document.getElementById("stat-alertas");
        
        if (fuentesEl) fuentesEl.innerText = data.fuentes || 0;
        if (noticiasEl) noticiasEl.innerText = data.noticias || 0;
        if (alertasEl) alertasEl.innerText = data.alertas || 0;
        
        actualizarCuadradosResumen();

<<<<<<< HEAD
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
=======
        // Refrescar gráficos si el usuario está en el Dashboard
        const dashboardView = document.getElementById('view-dashboard');
        if (dashboardView && !dashboardView.classList.contains('hidden')) {
            initCharts();
        }
    } catch (e) { 
        console.error("Error en estadísticas", e); 
>>>>>>> conexion
    }

    if (seccion === 'alertas') {
        vAlertas.classList.remove("hidden");
        bAlertas.className = "w-full text-left p-3 bg-blue-600 rounded-lg transition text-white";
        cargarAlertas();
    }
}

async function actualizarCuadradosResumen() {
    try {
        const res = await fetch(`${API_URL}/noticias`);
        const data = await res.json();
        const noticias = data.noticias || [];
        const total = noticias.length || 1;
        
<<<<<<< HEAD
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
=======
        // Obtener categorías dinámicamente para los cuadrados de resumen
        const resCategorias = await fetch(`${API_URL}/categorias`);
        const dataCategorias = await resCategorias.json();
        const categorias = dataCategorias.categorias || []; // Ya vienen en mayúsculas del backend

        const resumenDiv = document.getElementById("resumen-categorias");
        if (!resumenDiv) return;

        resumenDiv.innerHTML = ''; // Limpiar contenido existente

        categorias.forEach(cat => {
            const count = noticias.filter(n => (n[3] || n.categoria)?.toUpperCase() === cat).length;
            const porcentaje = Math.round((count / total) * 100);

            const temp = document.getElementById("tpl-categoria-card").content.cloneNode(true);
            
            temp.querySelector(".cat-name").innerText = cat;
            temp.querySelector(".cat-percentage").innerText = `${porcentaje}%`;
            
            const impactEl = temp.querySelector(".cat-impact");
            const colorMap = {
                'TECNOLOGIA': 'text-blue-500',
                'POLITICA': 'text-red-500',
                'ECONOMIA': 'text-emerald-500',
                'DEPORTES': 'text-orange-500',
                'SALUD': 'text-rose-500',
                'CULTURA': 'text-purple-500',
                'CIENCIA': 'text-indigo-500',
                'SOCIEDAD': 'text-pink-500',
                'INTERNACIONAL': 'text-cyan-600'
            };
            impactEl.classList.add(colorMap[cat] || 'text-slate-500');

            resumenDiv.appendChild(temp);
        });
    } catch(e) { 
        console.error("Error en resumen", e); 
    }
>>>>>>> conexion
}

// --- 4. GESTIÓN DE ALERTAS ---
async function cargarAlertas() {
    const user = localStorage.getItem("user");
    const container = document.getElementById("lista-alertas-container");
    if (!container) return;

    try {
        const res = await fetch(`${API_URL}/alertas?user=${user}`);
        const data = await res.json();
        container.innerHTML = "";
        
        if (data.alertas && data.alertas.length > 0) {
            data.alertas.forEach(alerta => {
                const temp = document.getElementById("tpl-alerta").content.cloneNode(true);
                const nombre = alerta.nombre || alerta[1];
                const keyword = alerta.keyword || alerta[2];
                const categoria = alerta.categoria || alerta[3];
                const frecuencia = alerta.frecuencia || alerta[4] || "DIARIA"; // Añadimos frecuencia
                const id = alerta.id || alerta[0];
                
                const nombreEl = temp.querySelector(".nombre-txt");
                const descEl = temp.querySelector(".desc-txt");
                const catEl = temp.querySelector(".cat-txt");
                const deleteBtn = temp.querySelector(".btn-delete");
                
                const frecEl = temp.querySelector(".frec-txt"); // Nuevo elemento para frecuencia

                if (nombreEl) nombreEl.innerText = nombre;
                if (descEl) descEl.innerText = `Búsqueda: ${keyword}`;
                if (catEl) catEl.innerText = categoria;
                if (frecEl) frecEl.innerText = frecuencia; // Mostrar frecuencia
                if (deleteBtn) deleteBtn.onclick = () => eliminarAlerta(id);
                
                container.appendChild(temp);
            });
        } else {
            const temp = document.getElementById("tpl-empty-state").content.cloneNode(true);
            temp.querySelector(".empty-txt").innerText = "No hay alertas configuradas";
            container.appendChild(temp);
        }
    } catch (e) { 
        console.error("Error cargando alertas", e); 
    }
}

<<<<<<< HEAD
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
=======
async function guardarAlerta() {
    const user = localStorage.getItem("user");
    const nombre = document.getElementById("alert-name").value;
    const keyword = document.getElementById("alert-keyword").value;
    const categoria = document.getElementById("alert-category").value;
    const frecuencia = document.getElementById("alert-frequency").value; // Obtener la frecuencia

    if (!nombre || !keyword) {
        alert("Completa el nombre y las palabras clave");
        return;
    }

    const payload = {
        nombre: nombre,
        keyword: keyword,
        categoria: categoria, 
        frecuencia: frecuencia, // Incluir la frecuencia en el payload
        user: user
    };

    try {
        const res = await fetch(`${API_URL}/alertas`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
>>>>>>> conexion
        });

        if (res.ok) {
            toggleModal('modal-alerta');
            cargarAlertas();
            actualizarStats(); // Esto también actualizará los cuadrados de resumen
            document.getElementById("alert-name").value = "";
            document.getElementById("alert-keyword").value = "";
            // document.getElementById("alert-category").value = ""; // Opcional: limpiar la selección
        } else {
            const data = await res.json();
            alert(data.detail || "La alerta ya existe o los datos son inválidos");
        }
    } catch (e) { 
        console.error("Error al guardar alerta", e);
        alert("Error de conexión");
    }
}

async function eliminarAlerta(id) {
    if (!confirm("¿Eliminar esta alerta?")) return;
    try {
        await fetch(`${API_URL}/alertas/${id}`, { method: 'DELETE' });
        cargarAlertas();
        actualizarStats();
    } catch (e) { 
        console.error(e);
        alert("Error al eliminar");
    }
}

// --- 5. PERFIL DE USUARIO ---
async function cargarDatosPerfil() {
    const user = localStorage.getItem("user");
    try {
        const res = await fetch(`${API_URL}/auth/profile/${user}`);
        if (!res.ok) return;
        const data = await res.json();
        
        const profileUserEl = document.getElementById("profile-user");
        const nombreInput = document.getElementById("perfil-nombre-input");
        const apellidosInput = document.getElementById("perfil-apellidos-input");
        const orgInput = document.getElementById("perfil-org-input");
        const emailInput = document.getElementById("perfil-email-input");
        const rolDisplay = document.getElementById("perfil-rol-display");
        
        if (profileUserEl) profileUserEl.innerText = data.nombre || data.user;
        if (nombreInput) nombreInput.value = data.nombre || "";
        if (apellidosInput) apellidosInput.value = data.apellidos || "";
        if (orgInput) orgInput.value = data.organizacion || "";
        if (emailInput) emailInput.value = data.email || "";
        if (rolDisplay) rolDisplay.innerText = (data.rol || "gestor").toUpperCase();
    } catch (e) { 
        console.error("Error cargando perfil", e); 
    }
}

async function actualizarPerfil() {
    const payload = {
        user: localStorage.getItem("user"),
        nuevo_user: document.getElementById("perfil-user-input")?.value || localStorage.getItem("user"),
        nombre: document.getElementById("perfil-nombre-input")?.value || "",
        apellidos: document.getElementById("perfil-apellidos-input")?.value || "",
        organizacion: document.getElementById("perfil-org-input")?.value || "",
        email: document.getElementById("perfil-email-input")?.value || ""
    };

    try {
        const res = await fetch(`${API_URL}/auth/profile`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            const data = await res.json();
            // Actualizar el nombre en el header inmediatamente
            localStorage.setItem("nombre", payload.nombre || payload.user);
            localStorage.setItem("user", data.nuevo_user || payload.user);
            
            // Actualizar los elementos de la interfaz sin recargar ni navegar
            const headerName = document.getElementById("header-user-name");
            if (headerName) headerName.innerText = payload.nombre || payload.user;
            
            const profileTitle = document.getElementById("profile-user");
            if (profileTitle) profileTitle.innerText = payload.nombre || payload.user;

            alert("Cambios guardados con éxito");
            const notif = document.getElementById("perfil-notificacion");
            if (notif) {
                notif.innerText = "Perfil actualizado correctamente";
                notif.classList.remove("hidden");
                setTimeout(() => notif.classList.add("hidden"), 3000);
            }
        } else {
            alert("Error al guardar cambios");
        }
    } catch (e) { 
        alert("Error al conectar con el servidor"); 
    }
}

function verificarEmail() {
    alert("Se enviará un código de verificación a tu email");
}

async function cambiarPassword() {
    const oldPass = document.getElementById("perfil-old-password").value;
    const newPass = document.getElementById("perfil-new-password").value;

    if (!oldPass || !newPass) {
        alert("Completa ambos campos de contraseña");
        return;
    }

    if (newPass.length < 4) {
        alert("La nueva contraseña debe tener al menos 4 caracteres");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/change-password`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                user: localStorage.getItem("user"),
                password_actual: oldPass,
                nueva_password: newPass
            })
        });
        
        if (res.ok) {
            alert("Contraseña cambiada con éxito");
            document.getElementById("perfil-old-password").value = "";
            document.getElementById("perfil-new-password").value = "";
        } else {
            const data = await res.json();
            alert(data.detail || "Error: Contraseña actual incorrecta");
        }
    } catch (e) {
        alert("Error de conexión");
    }
}

<<<<<<< HEAD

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
=======
function confirmarResetDesdePerfil() {
    toggleModal('modal-reset');
}

async function eliminarCuenta() {
    if (!confirm("¿SEGURO? Se borrarán todos tus datos permanentemente.")) return;
    
    const user = localStorage.getItem("user");
    const pass = prompt("Confirma tu contraseña para eliminar la cuenta:");
    if (!pass) return;

    try {
        const res = await fetch(`${API_URL}/auth/delete-account`, {
            method: "DELETE",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user: user, password: pass })
        });
        if (res.ok) {
            alert("Cuenta eliminada correctamente");
            logout();
        } else {
            const data = await res.json();
            alert(data.detail || "Contraseña incorrecta");
        }
    } catch (e) { 
        alert("Error de servidor"); 
    }
}

// --- 6. NAVEGACIÓN Y UTILIDADES ---
function navegar(viewId) {
    const sections = ['dashboard', 'resumen', 'alertas', 'fuentes', 'notificaciones', 'perfil'];
    sections.forEach(id => {
        const section = document.getElementById(`view-${id}`);
        if (section) section.classList.add('hidden');
    });
    
    const target = document.getElementById(`view-${viewId}`);
    if (target) target.classList.remove('hidden');

    const buttons = ['dashboard', 'resumen', 'alertas', 'fuentes', 'notificaciones', 'perfil'];
    buttons.forEach(id => {
        const btn = document.getElementById(`btn-${id}`);
        if (btn) btn.classList.remove('nav-active');
    });
    
    const btn = document.getElementById(`btn-${viewId}`);
    if (btn) btn.classList.add('nav-active');

    if (viewId === 'dashboard') initCharts();
    if (viewId === 'alertas') cargarAlertas();
    if (viewId === 'fuentes') cargarFuentes();
}

async function cargarFuentes() {
    const tbody = document.getElementById("tabla-rss-body");
    if (!tbody) return;
    if (!document.getElementById("tpl-fuente-row")) {
        return;
    }
    try {
        const res = await fetch(`${API_URL}/fuentes`);
        if (!res.ok) throw new Error("Error en la respuesta del servidor");
        
        const data = await res.json();
        tbody.innerHTML = "";
        const lista = data.fuentes || [];

        if (lista.length === 0) {
            const temp = document.getElementById("tpl-empty-state").content.cloneNode(true);
            temp.querySelector(".empty-txt").innerText = "No hay fuentes configuradas";
            tbody.appendChild(temp);
            return;
        }

        lista.forEach(fuente => {
            const temp = document.getElementById("tpl-fuente-row")?.content.cloneNode(true);
            if (!temp) return;
            // Extraer datos: el backend siempre devuelve objetos {url, categoria}
            const rssUrl = (typeof fuente === 'object' ? fuente.url : fuente) || "URL no válida";
            const categoria = (typeof fuente === 'object' ? fuente.categoria : "GENERAL") || "GENERAL";

            const urlEl = temp.querySelector(".fuente-url");
            const catEl = temp.querySelector(".fuente-cat");

            if (urlEl) urlEl.innerText = rssUrl;
            if (catEl) catEl.innerText = categoria.toUpperCase();

            tbody.appendChild(temp);
        });
    } catch(e) {
        console.error("Error en cargarFuentes:", e);
        tbody.innerHTML = "<tr><td colspan='3' class='p-4 text-center text-red-500'>Error al conectar con la API</td></tr>";
    }
}

function filtrarTabla() {
    const keyword = document.getElementById("filter-keyword")?.value.toLowerCase() || "";
    const category = document.getElementById("filter-category")?.value || "";
    const rows = document.querySelectorAll("#tabla-rss-body tr");
    
    // Función para normalizar texto: quita tildes, pasa a minúsculas y limpia espacios
    const normalizar = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();

    rows.forEach(row => {
        const rssCell = row.cells[1];
        const catCell = row.cells[2];
        const rssText = rssCell ? normalizar(rssCell.innerText) : "";
        const catText = catCell ? normalizar(catCell.innerText) : "";
        
        let show = true;
        if (keyword && !rssText.includes(normalizar(keyword))) show = false;
        if (category && !catText.includes(normalizar(category))) show = false;
        
        row.style.display = show ? "" : "none";
    });
}

function mostrarNuevaFuente() {
    const url = prompt("Introduce la URL del feed RSS:");
    if (url && url.startsWith("http")) {
        agregarFuente(url);
    } else if (url) {
        alert("URL inválida. Debe comenzar con http:// o https://");
    }
}

async function agregarFuente(url) {
    try {
        const res = await fetch(`${API_URL}/fuentes`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url: url })
        });
        if (res.ok) {
            alert("Fuente añadida correctamente");
            cargarFuentes();
            actualizarStats();
        } else {
            const data = await res.json();
            alert(data.mensaje || "Error al añadir fuente");
        }
    } catch(e) {
        alert("Error de conexión");
    }
}

function cargarNotificaciones() {
    const container = document.getElementById("lista-notificaciones-container");
    if (!container) return;
    
    const notificaciones = JSON.parse(localStorage.getItem("notificaciones") || "[]");
    
    if (notificaciones.length === 0) {
        const temp = document.getElementById("tpl-empty-state").content.cloneNode(true);
        temp.querySelector(".empty-txt").innerText = "No hay notificaciones";
        container.appendChild(temp);
        return;
    }
    
    container.innerHTML = "";
    notificaciones.forEach(notif => {
        const temp = document.getElementById("tpl-notificacion").content.cloneNode(true);
        const asuntoEl = temp.querySelector(".notif-asunto");
        const cuerpoEl = temp.querySelector(".notif-cuerpo");
        const fechaEl = temp.querySelector(".notif-fecha");
        
        if (asuntoEl) asuntoEl.innerText = notif.asunto;
        if (cuerpoEl) cuerpoEl.innerText = notif.cuerpo;
        if (fechaEl) fechaEl.innerText = notif.fecha;
        
        container.appendChild(temp);
    });
}

function marcarTodasLeidas() {
    localStorage.setItem("notificaciones", JSON.stringify([]));
    cargarNotificaciones();
    alert("Todas las notificaciones marcadas como leídas");
}

async function initCharts() {
    const c1 = document.getElementById('chartEvolucion');
    const c2 = document.getElementById('chartCategorias');
    if (!c1 || !c2) return;

    try {
        const res = await fetch(`${API_URL}/noticias`);
        const data = await res.json();
        const noticias = data.noticias || [];
        const totalNoticias = noticias.length || 1;

        // 1. Procesar datos para gráfico de categorías (Doughnut)
        const categoriasContador = {};
        // 2. Procesar datos para gráfico de evolución (Días de la semana)
        // JS getDay(): 0=Dom, 1=Lun... Mapeamos a [L,M,X,J,V,S,D] (índices 0-6)
        const diasContador = [0, 0, 0, 0, 0, 0, 0]; 
        const mappingDias = {1:0, 2:1, 3:2, 4:3, 5:4, 6:5, 0:6};

        noticias.forEach(n => {
            // n[3] es categoria, n[5] es fecha (si existe)
            const cat = (n[3] || "GENERAL").toUpperCase();
            categoriasContador[cat] = (categoriasContador[cat] || 0) + 1;

            if (n[5]) {
                const fecha = new Date(n[5]);
                const diaIndex = mappingDias[fecha.getDay()];
                if (diaIndex !== undefined) diasContador[diaIndex]++;
            }
        });

        const catData = Object.values(categoriasContador);
        // Crear etiquetas con el porcentaje incluido
        const catLabels = Object.keys(categoriasContador).map(cat => {
            const valor = categoriasContador[cat];
            const porcentaje = Math.round((valor / totalNoticias) * 100);
            return `${cat} (${porcentaje}%)`;
        });

        // Colores dinámicos para las categorías
        const colores = [
            '#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', 
            '#64748b', '#ec4899', '#06b6d4', '#f97316', '#84cc16'
        ];

        const ctx1 = c1.getContext('2d');
        const ctx2 = c2.getContext('2d');

        if (window.chart1) window.chart1.destroy();
        if (window.chart2) window.chart2.destroy();

        // Gráfico de Evolución (Noticias detectadas por día)
        window.chart1 = new Chart(ctx1, {
            type: 'line',
            data: { 
                labels: ['L','M','X','J','V','S','D'], 
                datasets: [{ 
                    label: 'Noticias',
                    data: diasContador, 
                    borderColor: '#2563eb', 
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    fill: true,
                    tension: 0.4 
                }] 
            },
            options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true }, x: { grid: { display: false } } } }
        });

        // Gráfico de Distribución por Categoría
        window.chart2 = new Chart(ctx2, {
            type: 'doughnut',
            data: { 
                labels: catLabels.length > 0 ? catLabels : ['SIN DATOS'], 
                datasets: [{ 
                    data: catData.length > 0 ? catData : [1], 
                    backgroundColor: colores.slice(0, catLabels.length || 1) 
                }] 
            },
            options: { 
                cutout: '70%', 
                plugins: { 
                    legend: { 
                        position: 'bottom',
                        labels: {
                            boxWidth: 12,
                            font: { size: 10, weight: 'bold' },
                            padding: 20
                        }
                    } 
                },
                maintainAspectRatio: false
            }
        });
    } catch (e) {
        console.error("Error al inicializar gráficos con datos reales:", e);
    }
}

function toggleModal(id) {
    const el = document.getElementById(id);
    if (el) el.classList.toggle('hidden');
}

function toggleAuth(showRegister) {
    const loginSection = document.getElementById("auth-login-section");
    const registerSection = document.getElementById("auth-register-section");
    if (loginSection) loginSection.classList.toggle("hidden", showRegister);
    if (registerSection) registerSection.classList.toggle("hidden", !showRegister);
    const errorEl = document.getElementById("auth-error");
    if (errorEl) errorEl.classList.add("hidden");
}

function mostrarError(msg) {
    const err = document.getElementById("auth-error");
    if (err) {
        err.innerText = msg;
        err.classList.remove("hidden");
        setTimeout(() => err.classList.add("hidden"), 4000);
    }
}

function actualizarFecha() {
    const d = new Date();
    const options = { day: 'numeric', month: 'long', year: 'numeric' };
    const el = document.getElementById("display-fecha");
    if (el) el.innerText = d.toLocaleDateString('es-ES', options).toUpperCase();
}

async function cargarCategoriasDinamicas() {
    try {
        const res = await fetch(`${API_URL}/categorias`);
        const data = await res.json();
        const categorias = data.categorias || [];

        const alertCategorySelect = document.getElementById("alert-category");
        const filterCategorySelect = document.getElementById("filter-category");

        // Rellenar el desplegable de categorías en el modal de alerta
        if (alertCategorySelect) {
            alertCategorySelect.innerHTML = ''; // Limpiar opciones existentes
            categorias.forEach(cat => {
                const option = document.createElement("option");
                option.value = cat;
                option.innerText = cat;
                alertCategorySelect.appendChild(option);
            });

            // Rellenar el desplegable de frecuencia en el modal de alerta
            const alertFrequencySelect = document.getElementById("alert-frequency");
            if (alertFrequencySelect) {
                alertFrequencySelect.innerHTML = '';
                ['DIARIA', 'SEMANAL'].forEach(freq => { // Opciones de frecuencia
                    const option = document.createElement("option");
                    option.value = freq;
                    option.innerText = freq;
                    alertFrequencySelect.appendChild(option);
                });
            }
        }

        // Rellenar el desplegable de filtro de categorías en la sección de fuentes
        if (filterCategorySelect) {
            filterCategorySelect.innerHTML = ''; 
            const defaultOpt = document.createElement("option");
            defaultOpt.value = "";
            defaultOpt.innerText = "TODAS LAS CATEGORIAS";
            filterCategorySelect.appendChild(defaultOpt);

            categorias.forEach(cat => {
                const option = document.createElement("option");
                option.value = cat;
                option.innerText = cat;
                filterCategorySelect.appendChild(option);
            });
        }
    } catch (e) {
        console.error("Error cargando categorías dinámicas", e);
    }
}
>>>>>>> conexion
