// Se añade el prefijo /api/v1 para coincidir con el backend
const API_URL = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') 
    ? `http://${window.location.hostname}:8000/api/v1` 
    : `${window.location.origin}/api/v1`;

// Configuración de estilos de categorías fuera de la lógica de negocio
const CATEGORY_COLORS = {
    'ARTES, CULTURA, ENTRETENIMIENTO Y MEDIOS': 'text-purple-500',
    'CATÁSTROFES Y ACCIDENTES': 'text-red-600',
    'CIENCIA Y TECNOLOGÍA': 'text-blue-500',
    'CONFLICTO, GUERRA Y PAZ': 'text-red-800',
    'DEPORTE': 'text-orange-500',
    'CRIMEN, LEY Y JUSTICIA': 'text-rose-600',
    'ECONOMÍA, NEGOCIOS Y FINANZAS': 'text-emerald-500',
    'EDUCACIÓN': 'text-indigo-500',
    'MEDIOAMBIENTE': 'text-green-500',
    'SALUD': 'text-rose-500',
    'INTERÉS HUMANO': 'text-pink-500',
    'TRABAJO': 'text-amber-500',
    'ESTILO DE VIDA Y OCIO': 'text-cyan-500',
    'POLÍTICA': 'text-red-500',
    'RELIGIÓN Y CREENCIAS': 'text-violet-500',
    'SOCIEDAD': 'text-pink-400',
    'CLIMA Y TIEMPO': 'text-sky-500',
};
// Añadimos color para la nueva categoría 'Sucesos'
CATEGORY_COLORS['SUCESOS'] = 'text-amber-600';

// Cache global para resolver nombres de categorías por ID
let CATEGORIES_CACHE = {};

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
    if (userNameEl && nombre) {
        userNameEl.innerText = nombre;
    }

    cargarDatosPerfil();
    cargarCategoriasDinamicas();
    actualizarStats();
    navegar('dashboard');

    setInterval(() => { if (localStorage.getItem("token")) actualizarResumenPeriodico(); }, 30000);
}

// Helper para fetch con timeout (evita que la UI se congele si el backend no responde)
async function fetchWithTimeout(resource, options = {}, timeout = 5000) {
    const controller = new AbortController();
    const id = setTimeout(() => controller.abort(), timeout);
    const response = await fetch(resource, { ...options, signal: controller.signal });
    clearTimeout(id);
    return response;
}

function logout() {
    localStorage.clear();
    window.location.reload();
}

async function login() {
    const user = document.getElementById("login-user").value.trim();
    const pass = document.getElementById("login-password").value.trim();

    if (!user || !pass) {
        mostrarError("Completa todos los campos");
        return;
    }

    const loginBtn = document.querySelector("#auth-login-section button[type='submit']");
    if (loginBtn) {
        loginBtn.disabled = true;
        loginBtn.innerText = "...";
    }

    try {
        const res = await fetchWithTimeout(`${API_URL}/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email: user, password: pass })
        });
        const data = await res.json();

        if (res.ok) {
            localStorage.setItem("token", data.access_token);
            localStorage.setItem("user_email", user);

            // Buscamos los datos del usuario logueado para obtener su ID y Nombre
            try {
                const usersRes = await fetch(`${API_URL}/users`, {
                    headers: { "Authorization": `Bearer ${data.access_token}` }
                });
                const users = await usersRes.json();
                const currentUser = users.find(u => u.email === user);
                
                if (currentUser) {
                    localStorage.setItem("user_id", currentUser.id);
                    localStorage.setItem("nombre", currentUser.last_name); 
                    localStorage.setItem("user", currentUser.first_name);
                    iniciarApp();
                }
            } catch (e) {
                mostrarError("Error al recuperar datos de sesión");
            }
        } else {
            mostrarError(data);
        }
    } catch (e) {
        if (e.name === 'AbortError') {
            mostrarError("El servidor está tardando demasiado en responder.");
        } else {
            console.error("Fallo de conexión en login:", e);
            mostrarError("No se pudo conectar con el backend. Verifica que Docker esté corriendo.");
        }
    }
    finally {
        if (loginBtn) {
            loginBtn.disabled = false;
            loginBtn.innerText = "Entrar"; // Restaura el texto original
        }
    }
}

async function register() {
    const user = document.getElementById("register-user").value.trim();
    const pass = document.getElementById("register-password").value.trim();
    const email = document.getElementById("register-email").value.trim();
    const nombre = document.getElementById("register-nombre").value.trim();
    const apellidos = document.getElementById("register-apellidos").value.trim();
    const org = document.getElementById("register-org").value.trim();
    const phone = (document.getElementById("register-phone") && document.getElementById("register-phone").value.trim()) || "";

    if (!user || !pass || !email || !nombre) {
        mostrarError("Completa los campos obligatorios (ID usuario, nombre, email, contraseña)");
        return;
    }

    if (phone && !/^\d{9}$/.test(phone)) {
        mostrarError("El teléfono debe tener 9 dígitos numéricos");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                email: email,
                password: pass,
                first_name: user,
                last_name: `${nombre} ${apellidos}`,
                organization: org,
                role_ids: [2],
                phone: phone || undefined
            })
        });
        
        if (res.ok) {
            alert("Registro completado. Ya puedes iniciar sesión.");
            toggleAuth(false);
            document.getElementById("register-password").value = "";
            document.getElementById("register-email").value = "";
            document.getElementById("register-nombre").value = "";
            document.getElementById("register-apellidos").value = "";
            document.getElementById("register-org").value = "";
            const phoneEl = document.getElementById("register-phone"); if (phoneEl) phoneEl.value = "";
            const errorEl = document.getElementById("auth-error");
            if (errorEl) errorEl.classList.add("hidden");
        } else {
            const data = await res.json();
            mostrarError(data);
        }
    } catch (e) { 
        mostrarError("Error de servidor"); 
    }
}

async function solicitarReset() {
    const email = document.getElementById("reset-email").value.trim();
    if (!email) {
        alert("Introduce tu email");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/forgot-password`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email: email })
        });

        if (res.ok) {
            // Pasamos al paso 2 independientemente de si el email existe (seguridad)
            document.getElementById("reset-step-1").classList.add("hidden");
            document.getElementById("reset-step-2").classList.remove("hidden");
        } else {
            const data = await res.json();
            alert(data.detail || "Error al procesar la solicitud");
        }
    } catch (e) {
        alert("Error de conexión");
    }
}

async function confirmarReset() {
    const token = document.getElementById("reset-token").value.trim();
    const pass = document.getElementById("reset-new-password").value.trim();

    if (!token || !pass) {
        alert("Completa todos los campos");
        return;
    }

    try {
        const res = await fetch(`${API_URL}/auth/reset-password/confirm`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ token: token, new_password: pass })
        });

        if (res.ok) {
            alert("Contraseña actualizada con éxito. Ya puedes iniciar sesión.");
            toggleModal('modal-reset');
            _resetModalState();
        } else {
            const data = await res.json();
            alert(data.detail || "Código inválido o expirado");
        }
    } catch (e) {
        alert("Error de conexión");
    }
}

function _resetModalState() {
    const s1 = document.getElementById("reset-step-1");
    const s2 = document.getElementById("reset-step-2");
    if (s1) s1.classList.remove("hidden");
    if (s2) s2.classList.add("hidden");
    ["reset-email", "reset-token", "reset-new-password"].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = "";
    });
}

function mostrarReset() {
    _resetModalState();
    toggleModal('modal-reset');
}

async function actualizarStats() {
    try {
        const userId = localStorage.getItem("user_id");
        const res = await fetch(`${API_URL}/stats`, { headers: getAuthHeaders() });
        const statsList = await res.json();
        const metrics = (statsList && statsList.length > 0) ? statsList[0].metrics : [];
        console.log("Frontend: Metrics from /stats:", metrics);
        
        const fuentesEl = document.getElementById("stat-fuentes");
        const noticiasEl = document.getElementById("stat-noticias");
        const alertasEl = document.getElementById("stat-alertas");
        const catStatEl = document.getElementById("stat-categorias");
        
        // Filtramos solo las métricas que no son de historial para el conteo general y el donut
        const categoryMetrics = metrics.filter(m => !m.name.startsWith("DAY_"));
        const totalNoticiasEncontradas = categoryMetrics.reduce((acc, m) => acc + (parseFloat(m.value) || 0), 0);
        
        if (noticiasEl) noticiasEl.innerText = totalNoticiasEncontradas;

        // Obtener conteo de fuentes
        const resFuentes = await fetch(`${API_URL}/information-sources`, { headers: getAuthHeaders() });
        const fuentesData = await resFuentes.json();
        if (fuentesEl) fuentesEl.innerText = (fuentesData || []).length;

        // Obtener conteo de alertas del usuario
        const resAlertas = await fetch(`${API_URL}/users/${userId}/alerts`, { headers: getAuthHeaders() });
        const alertasData = await resAlertas.json();
        if (alertasEl) alertasEl.innerText = (alertasData || []).length;

        // Obtener conteo de categorías
        const resCats = await fetch(`${API_URL}/categories`, { headers: getAuthHeaders() });
        const catsData = await resCats.json();
        if (catStatEl) catStatEl.innerText = (catsData || []).length;
        
        actualizarCuadradosResumen(categoryMetrics);

        const dashboardView = document.getElementById('view-dashboard');
        if (dashboardView && !dashboardView.classList.contains('hidden')) {
            initCharts(metrics);
        }
    } catch (e) { 
        console.error("Error en estadísticas", e); 
    }
}

function actualizarCuadradosResumen(metrics) {
    const totalValue = metrics.reduce((acc, curr) => acc + curr.value, 0) || 1;
    const resumenDiv = document.getElementById("resumen-categorias");
    if (!resumenDiv) return;

    resumenDiv.innerHTML = '';

    metrics.forEach(item => {
        const catKey = (item.name || "").toUpperCase();
        const t = translations[currentLang] || translations.es;
        const translatedCat = (t.categorias && t.categorias[catKey]) ? t.categorias[catKey] : catKey;
        const porcentaje = Math.round((item.value / totalValue) * 100);

        const temp = document.getElementById("tpl-categoria-card").content.cloneNode(true);
        
        temp.querySelector(".cat-name").innerText = translatedCat;
        temp.querySelector(".cat-percentage").innerText = `${porcentaje}%`;
        const impactEl = temp.querySelector(".cat-impact");
        if (impactEl) impactEl.classList.add(CATEGORY_COLORS[catKey] || 'text-slate-500');

        resumenDiv.appendChild(temp);
    });
}

async function cargarAlertas() {
    const userId = localStorage.getItem("user_id");
    const container = document.getElementById("lista-alertas-container");
    if (!container) return;

    try {
        const res = await fetch(`${API_URL}/users/${userId}/alerts`, { headers: getAuthHeaders() });
        const data = await res.json();
        container.innerHTML = "";
        const t = translations[currentLang] || translations.es;
        
        if (data && data.length > 0) {
            data.forEach(alerta => {
                const temp = document.getElementById("tpl-alerta").content.cloneNode(true);
                const nombre = alerta.name;
                const keyword = alerta.descriptors.join(", ");
                const categoria = alerta.categories.map(c => c.label).join(", ");
                const frecuencia = alerta.cron_expression;
                const id = alerta.id;
                
                const nombreEl = temp.querySelector(".nombre-txt");
                const descEl = temp.querySelector(".desc-txt");
                const catEl = temp.querySelector(".cat-txt");
                const deleteBtn = temp.querySelector(".btn-delete");
                
                const frecEl = temp.querySelector(".frec-txt");

                if (nombreEl) nombreEl.innerText = nombre;
                if (descEl) descEl.innerText = keyword;
                if (catEl) catEl.innerText = categoria;
                
                // Traducir frecuencia cron a algo legible
                let readableFreq = frecuencia;
                if (frecuencia.includes("*/")) {
                   const val = frecuencia.split("/")[1].split(" ")[0];
                   const unit = frecuencia.includes("0 */") ? t.unidades.HOURS : t.unidades.MINUTES;
                   readableFreq = `${val} ${unit}`;
                }
                if (frecEl) frecEl.innerText = readableFreq;

                if (deleteBtn) deleteBtn.onclick = () => eliminarAlerta(id);
                
                container.appendChild(temp);
            });
        } else {
            const temp = document.getElementById("tpl-empty-state").content.cloneNode(true);
            temp.querySelector(".empty-txt").innerText = t.no_alertas || "No alerts";
            container.appendChild(temp);
        }
    } catch (e) { 
        console.error("Error cargando alertas", e); 
    }
}

// Estado compartido entre los dos pasos del modal
const _alertaDraft = { sinonimosSeleccionados: [], fuentesSeleccionadas: [] };

/* abre el modal de sinónimos y lanza la generación */
async function abrirModalSinonimos() {
    const nombre  = document.getElementById("alert-name").value.trim();
    const keyword = document.getElementById("alert-keyword").value.trim();
    const categoria = document.getElementById("alert-category").value;
    if (!nombre || !keyword) {
        alert("Completa el nombre y las palabras clave");
        return;
    }

    // Resetea el estado
    _alertaDraft.sinonimosSeleccionados = [];
    _alertaDraft.fuentesSeleccionadas   = [];

    // Actualiza el label de la keyword
    const labelEl = document.getElementById("sin-keyword-label");
    if (labelEl) labelEl.textContent = keyword;

    toggleModal('modal-alerta');
    toggleModal('modal-sinonimos');
    _generarSinonimos(keyword, categoria);
    _cargarFuentesEnModal();
}

/** Vuelve al modal de alerta desde el de sinónimos */
function volverAlModalAlerta() {
    toggleModal('modal-sinonimos');
    toggleModal('modal-alerta');
}

/** Genera sinónimos via Anthropic API y los muestra como chips seleccionables */
async function _generarSinonimos(keyword, category) {
    const loadingEl = document.getElementById("sin-loading");
    const errorEl   = document.getElementById("sin-error");
    const chipsEl   = document.getElementById("sin-chips");

    // Reset UI
    loadingEl.classList.remove("hidden");
    errorEl.classList.add("hidden");
    chipsEl.style.display = "none";
    chipsEl.innerHTML = "";

    try {
        const response = await fetch(`${API_URL}/sinonimos`, {
            method: "POST",
            headers: { "Content-Type": "application/json", ...getAuthHeaders() },
            body: JSON.stringify({ keyword, category })
        });

        if (!response.ok) {
            console.warn("La API de sinónimos respondió con error:", response.status);
            throw new Error("api_fail");
        }
        const data = await response.json();
        const sinonimos = data.sinonimos || [];

        loadingEl.classList.add("hidden");

        if (sinonimos.length === 0) {
            errorEl.innerText = currentLang === 'en' ? "No related terms found." : "No se encontraron términos relacionados.";
            errorEl.classList.remove("hidden");
            return;
        }

        chipsEl.style.display = "flex";
        sinonimos.forEach(sin => {
            const chip = document.createElement("button");
            chip.type = "button";
            chip.textContent = sin;
            chip.dataset.sin = sin;
            chip.className = [
                "sin-chip px-3 py-2 rounded-xl border-2 border-slate-200",
                "text-[10px] font-black uppercase transition-all duration-150",
                "hover:border-blue-400 hover:text-blue-600"
            ].join(" ");
            chip.addEventListener("click", () => _toggleSinonimo(chip, sin));
            chipsEl.appendChild(chip);
        });

    } catch (e) {
        console.error("Error generando sinónimos:", e);
        loadingEl.classList.add("hidden");
        errorEl.classList.remove("hidden");
    }
}

/** Activa/desactiva un chip de sinónimo */
function _toggleSinonimo(chip, sin) {
    const idx = _alertaDraft.sinonimosSeleccionados.indexOf(sin);
    if (idx === -1) {
        _alertaDraft.sinonimosSeleccionados.push(sin);
        chip.classList.remove("border-slate-200", "text-slate-700");
        chip.classList.add("border-blue-600", "bg-blue-600", "text-white");
    } else {
        _alertaDraft.sinonimosSeleccionados.splice(idx, 1);
        chip.classList.remove("border-blue-600", "bg-blue-600", "text-white");
        chip.classList.add("border-slate-200", "text-slate-700");
    }
}

/** Carga las fuentes RSS disponibles y las muestra como checkboxes */
async function _cargarFuentesEnModal() {
    const loadEl  = document.getElementById("fuentes-loading");
    const errEl   = document.getElementById("fuentes-error");
    const listEl  = document.getElementById("fuentes-list");
    const emptyEl = document.getElementById("fuentes-empty");

    loadEl.classList.remove("hidden");
    errEl.classList.add("hidden");
    listEl.style.display  = "none";
    emptyEl.style.display = "none";
    listEl.innerHTML = "";

    try {
        const res  = await fetch(`${API_URL}/information-sources`, { headers: getAuthHeaders() });
        if (!res.ok) throw new Error("error");
        const data = await res.json();
        const lista = data || [];

        loadEl.classList.add("hidden");

        if (lista.length === 0) {
            emptyEl.style.display = "block";
            return;
        }

        listEl.style.display = "block";
        lista.forEach((fuente, i) => {
            const id  = `fuente-check-${i}`;
            const url = fuente.url || fuente.name || "";
            const nombre = fuente.name || url;

            const row = document.createElement("label");
            row.htmlFor = id;
            row.className = [
                "fuente-row flex items-start gap-3 p-3 rounded-2xl border-2 border-slate-100",
                "cursor-pointer transition-all duration-150 hover:border-blue-200 hover:bg-blue-50"
            ].join(" ");

            const cb = document.createElement("input");
            cb.type = "checkbox";
            cb.id   = id;
            cb.className = "mt-0.5 accent-blue-600 w-4 h-4 flex-shrink-0";
            cb.addEventListener("change", () => {
                if (cb.checked) {
                    _alertaDraft.fuentesSeleccionadas.push(fuente);
                    row.classList.add("border-blue-400", "bg-blue-50");
                } else {
                    _alertaDraft.fuentesSeleccionadas = _alertaDraft.fuentesSeleccionadas.filter(f => f !== fuente);
                    row.classList.remove("border-blue-400", "bg-blue-50");
                }
            });

            const info = document.createElement("div");
            info.className = "min-w-0";
            info.innerHTML = `
                <p class="text-[10px] font-black uppercase text-slate-700 truncate">${nombre}</p>
                <p class="text-[9px] text-slate-400 truncate">${url}</p>
            `;

            row.appendChild(cb);
            row.appendChild(info);
            listEl.appendChild(row);
        });

    } catch (e) {
        console.error("Error cargando fuentes en modal:", e);
        loadEl.classList.add("hidden");
        errEl.classList.remove("hidden");
    }
}

/** Confirma selecciones y guarda la alerta definitivamente */
async function confirmarYGuardarAlerta() {
    const userId   = localStorage.getItem("user_id");
    const nombre   = document.getElementById("alert-name").value.trim();
    const keyword  = document.getElementById("alert-keyword").value.trim();
    const selectCategoria = document.getElementById("alert-category");

    const categoriaCode = selectCategoria.value;

    const categoriaLabel =
        selectCategoria.options[selectCategoria.selectedIndex].text;
    const freqValue = document.getElementById("alert-frequency-value")?.value || 1;
    const freqUnit  = document.getElementById("alert-frequency-unit")?.value || 'HOURS';
    const t = translations[currentLang] || translations.es;
    /*"ia, robot" a "ia", "robot"*/
    const descriptors = [
        ...keyword
            .split(",")
            .map(d => d.trim().toLowerCase())
            .filter(d => d !== ""),
        ..._alertaDraft.sinonimosSeleccionados
    ]
    .filter(Boolean);

    // eliminar duplicados
    const uniqueDescriptors = [...new Set(descriptors)];

    // Construcción dinámica de expresión CRON basada en valor y unidad
    let cron = '0 0 * * *'; 
    if (freqUnit === 'MINUTES') {
        cron = `*/${freqValue} * * * *`;
    } else if (freqUnit === 'HOURS') {
        cron = `0 */${freqValue} * * *`;
    } else if (freqUnit === 'DAYS') {
        cron = `0 0 */${freqValue} * *`;
    } else if (freqUnit === 'WEEKS') {
        cron = `0 0 * * 0`; // Simplificado a semanal (Domingos)
    }

    const payload = {
        name: nombre,
        descriptors: uniqueDescriptors,
        categories: [{
            code: categoriaCode,
            label: categoriaLabel
        }],
        information_sources_ids: _alertaDraft.fuentesSeleccionadas.map(f => String(f.id)),
        cron_expression: cron
    };

    // Botón de guardar: estado cargando
    const saveBtn = document.querySelector("#modal-sinonimos button[onclick='confirmarYGuardarAlerta()']");
    if (saveBtn) { saveBtn.disabled = true; saveBtn.textContent = "GUARDANDO..."; }

    try {
        const res = await fetch(`${API_URL}/users/${userId}/alerts`, {
            method: "POST",
            headers: { "Content-Type": "application/json", ...getAuthHeaders() },
            body: JSON.stringify(payload)
        });

        if (res.ok) {
            const newAlert = await res.json();

            // Trigger de procesamiento inmediato
            await fetch(`${API_URL}/users/${userId}/alerts/${newAlert.id}/process`, {
                method: "POST",
                headers: getAuthHeaders()
            }).catch(() => {});

            // Cierra ambos modales y limpia
            toggleModal('modal-sinonimos');
            document.getElementById("alert-name").value    = "";
            document.getElementById("alert-keyword").value = "";
            _alertaDraft.sinonimosSeleccionados = [];
            _alertaDraft.fuentesSeleccionadas   = [];

            cargarAlertas();
            actualizarStats();
        } else {
            const data = await res.json();
            alert(data.detail || "La alerta ya existe o los datos son inválidos");
        }
    } catch (e) {
        console.error("Error al guardar alerta", e);
        alert("Error de conexión");
    } finally {
        if (saveBtn) { saveBtn.disabled = false; saveBtn.textContent = "GUARDAR ALERTA"; }
    }
}

// Mantiene la función original por compatibilidad con cualquier llamada directa
async function guardarAlerta() {
    await abrirModalSinonimos();
}

async function eliminarAlerta(id) {
    const userId = localStorage.getItem("user_id");
    if (!confirm("¿Eliminar esta alerta?")) return;
    try {
        await fetch(`${API_URL}/users/${userId}/alerts/${id}`, { 
            method: 'DELETE',
            headers: getAuthHeaders()
        });
        cargarAlertas();
        actualizarStats();
    } catch (e) { 
        console.error(e);
        alert("Error al eliminar");
    }
}

async function cargarDatosPerfil() {
    const userId = localStorage.getItem("user_id");
    try {
        const res = await fetch(`${API_URL}/users/${userId}`, { headers: getAuthHeaders() });
        if (!res.ok) return;
        const data = await res.json();
        
        const profileUserEl = document.getElementById("profile-user");
        const nombreInput = document.getElementById("perfil-nombre-input");
        const apellidosInput = document.getElementById("perfil-apellidos-input");
        const orgInput = document.getElementById("perfil-org-input");
        const emailInput = document.getElementById("perfil-email-input");
        const rolDisplay = document.getElementById("perfil-rol-display");

        if (profileUserEl) profileUserEl.innerText = data.first_name;
        if (nombreInput && data.last_name) {
            const parts = data.last_name.split(" ");
            nombreInput.value = parts[0] || "";
            if (apellidosInput) {
                apellidosInput.value = parts.slice(1).join(" ") || "";
            }
        }
        if (orgInput) orgInput.value = data.organization || "";
        if (emailInput) emailInput.value = data.email || "";
        if (rolDisplay) rolDisplay.innerText = (data.role_ids && data.role_ids.includes(1) ? "ADMIN" : "USER");
    } catch (e) { 
        console.error("Error cargando perfil", e); 
    }
}

async function actualizarPerfil() {
    const userId = localStorage.getItem("user_id");
    const nombre = document.getElementById("perfil-nombre-input")?.value || "";
    const apellidos = document.getElementById("perfil-apellidos-input")?.value || "";

    const payload = {
        first_name: localStorage.getItem("user"),
        last_name: `${nombre} ${apellidos}`.trim() || "Usuario",
        organization: document.getElementById("perfil-org-input")?.value || "",
        email: document.getElementById("perfil-email-input")?.value || ""
    };

    try {
        const res = await fetch(`${API_URL}/users/${userId}`, {
            method: "PUT",
            headers: { 
                "Content-Type": "application/json",
                ...getAuthHeaders()
            },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            localStorage.setItem("nombre", payload.last_name);
            const userNameEl = document.getElementById("header-user-name");
            if (userNameEl) userNameEl.innerText = payload.last_name;
            const profileUserEl = document.getElementById("profile-user");
            if (profileUserEl) profileUserEl.innerText = payload.first_name;

            const notif = document.getElementById("perfil-notificacion");
            if (notif) {
                notif.innerText = "Perfil actualizado correctamente";
                notif.classList.remove("hidden");
                notif.classList.add("text-emerald-500");
                setTimeout(() => notif.classList.add("hidden"), 3000);
            }
        } else {
            alert("Error al guardar cambios");
        }
    } catch (e) { 
        alert("Error al conectar con el servidor"); 
    }
}

async function cambiarPassword() {
    const userId = localStorage.getItem("user_id");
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
        const res = await fetch(`${API_URL}/users/${userId}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json", ...getAuthHeaders() },
            body: JSON.stringify({
                password: newPass // Send only the new password, backend will hash it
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

function confirmarResetDesdePerfil() {
    toggleModal('modal-reset');
}

async function eliminarCuenta() {
    if (!confirm("¿SEGURO? Se borrarán todos tus datos permanentemente.")) return;
    
    const userId = localStorage.getItem("user_id");
    const pass = prompt("Confirma tu contraseña para eliminar la cuenta:");
    if (!pass) return;

    try {
        const res = await fetch(`${API_URL}/users/${userId}`, { // Correct endpoint for deleting user
            method: "DELETE",
            headers: getAuthHeaders() // Token is enough for authentication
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

function navegar(viewId) {
    const sections = ['dashboard', 'resumen', 'alertas', 'fuentes', 'notificaciones', 'noticias', 'perfil'];
    sections.forEach(id => {
        const section = document.getElementById(`view-${id}`);
        if (section) section.classList.add('hidden');
    });

    const target = document.getElementById(`view-${viewId}`);
    if (target) target.classList.remove('hidden');

    const buttons = ['dashboard', 'resumen', 'alertas', 'fuentes', 'notificaciones', 'noticias', 'perfil'];
    buttons.forEach(id => {
        const btn = document.getElementById(`btn-${id}`);
        if (btn) btn.classList.remove('nav-active');
    });

    const btn = document.getElementById(`btn-${viewId}`);
    if (btn) btn.classList.add('nav-active');

    if (viewId === 'dashboard') actualizarStats();
    if (viewId === 'alertas') cargarAlertas();
    if (viewId === 'fuentes') cargarFuentes();
    if (window._notifPollingInterval) {
    clearInterval(window._notifPollingInterval);
    window._notifPollingInterval = null;
    }
    if (viewId === 'notificaciones') {
        window._notifPollingInterval = setInterval(cargarNotificaciones, 5000);
    }
    if (viewId === 'notificaciones') cargarNotificaciones();
    if (viewId === 'resumen') cargarNubePalabras();
    if (viewId === 'noticias') buscarNoticias();
}

function getAuthHeaders() {
    const token = localStorage.getItem("token");
    return token ? { "Authorization": `Bearer ${token}` } : {};
}

// Visualización de temas mediante nubes de palabras por categoría
async function cargarNubePalabras() {
    const container = document.getElementById("word-cloud-container");
    const categoria = document.getElementById("resumen-selector-categoria")?.value || "GENERAL";
    if (!container) return;

    try {
        const res = await fetch(`${API_URL}/stats`, { headers: getAuthHeaders() });
        const data = await res.json();
        
        d3.select("#word-cloud-container").selectAll("*").remove();
        
        if (!data || data.length === 0) {
            const empty = document.getElementById("tpl-empty-state").content.cloneNode(true);
            empty.querySelector(".empty-txt").innerText = "No hay datos suficientes para generar la nube";
            container.appendChild(empty);
            return;
        }

        const width = container.offsetWidth;
        const height = 400;
        const svg = d3.select("#word-cloud-container").append("svg")
            .attr("width", width)
            .attr("height", height)
            .append("g")
            .attr("transform", `translate(${width/2},${height/2})`);

        const metricsRaw = (data && data[0]?.metrics) || [];
        const metrics = metricsRaw.filter(m => !m.name.startsWith("DAY_"));

        const fontScale = d3.scaleLinear()
            .domain([d3.min(metrics, d => d.value) || 0, d3.max(metrics, d => d.value) || 1])
            .range([12, 60]);

        svg.selectAll("text")
            .data(metrics)
            .enter().append("text")
            .style("font-size", d => `${fontScale(d.value)}px`)
            .style("font-weight", "900")
            .style("fill", () => d3.schemeCategory10[Math.floor(Math.random() * 10)])
            .attr("text-anchor", "middle")
            .attr("transform", () => {
                const x = (Math.random() - 0.5) * width * 0.8;
                const y = (Math.random() - 0.5) * height * 0.7;
                return `translate(${x},${y})`;
            })
            .text(d => d.name.toUpperCase())
            .attr("class", "cursor-pointer hover:opacity-70 transition-opacity")
            .append("title")
            .text(d => `Frecuencia: ${d.value}`);
            
    } catch (e) {
        console.error("Error cargando nube de palabras", e);
    }
}

async function cargarFuentes() {
    const tbody = document.getElementById("tabla-rss-body");
    if (!tbody) return;
    if (!document.getElementById("tpl-fuente-row")) {
        return;
    }
    try {
        // Cargamos fuentes y canales en paralelo (Mucho más rápido)
        const [resFuentes, resCanales] = await Promise.all([
            fetch(`${API_URL}/information-sources`, { headers: getAuthHeaders() }),
            fetch(`${API_URL}/rss-channels`, { headers: getAuthHeaders() })
        ]);

        const fuentes = await resFuentes.json();
        const canales = await resCanales.json();
        
        tbody.innerHTML = "";

        if (!fuentes || fuentes.length === 0) {
            const temp = document.getElementById("tpl-empty-state").content.cloneNode(true);
            temp.querySelector(".empty-txt").innerText = translations[currentLang].no_fuentes;
            tbody.appendChild(temp);
            return;
        }

        // Creamos un mapa de SourceID -> CategoryID para búsqueda instantánea
        const sourceToCategory = {};
        canales.forEach(c => { sourceToCategory[c.information_source_id] = c.category_id; });

        fuentes.forEach(fuente => {
            const temp = document.getElementById("tpl-fuente-row")?.content.cloneNode(true);
            if (!temp) return;

            const rssUrl = fuente.url || "URL no válida";
            const categoryId = sourceToCategory[fuente.id];
            const categoriaName = CATEGORIES_CACHE[categoryId] || "GENERAL";

            const urlEl = temp.querySelector(".fuente-url");
            const catEl = temp.querySelector(".fuente-cat");

            if (urlEl) urlEl.innerText = rssUrl;
            if (catEl) catEl.innerText = categoriaName.toUpperCase();

            tbody.appendChild(temp);
        });
    } catch(e) {
        console.error("Error en cargarFuentes:", e);
        tbody.innerHTML = "";
        const temp = document.getElementById("tpl-table-error").content.cloneNode(true);
        temp.querySelector(".table-error-msg").innerText = "No se pudo conectar con el servidor de fuentes";
        tbody.appendChild(temp);
    }
}

async function mostrarNuevaFuente() {
    const url = prompt("Introduce la URL del feed RSS:");
    if (!url || !url.startsWith("http")) {
        if (url) alert("URL inválida. Debe comenzar con http:// o https://");
        return;
    }

    try {
        // Obtenemos las categorías configuradas para que el usuario elija una
        const res = await fetch(`${API_URL}/categories`, { headers: getAuthHeaders() });
        const categories = await res.json();
        const t = translations[currentLang] || translations.es;

        if (!categories || categories.length === 0) {
            await agregarFuente(url);
            return;
        }

        let msg = (currentLang === 'en' ? "Select a category (enter the number):" : "Selecciona una categoría (introduce el número):") + "\n";
        categories.forEach((cat, idx) => {
            const catName = (t.categorias && t.categorias[cat.name.toUpperCase()]) || cat.name;
            msg += `${idx + 1}. ${catName}\n`;
        });

        const choice = prompt(msg);
        if (choice === null) return; // Cancelado

        const selectedIdx = parseInt(choice) - 1;

        if (selectedIdx >= 0 && selectedIdx < categories.length) {
            await agregarFuente(url, categories[selectedIdx].id);
        } else {
            alert("Opción no válida. Se asignará la categoría por defecto.");
            await agregarFuente(url);
        }
    } catch (e) {
        console.error("Error al obtener categorías:", e);
        await agregarFuente(url);
    }
}

async function agregarFuente(url, categoryId = null) {
    try {
        // Generamos un nombre amigable basado en el dominio (ej: RTVE)
        const domain = url.split('//').pop().split('/')[0].replace('www.', '').split('.')[0].toUpperCase();
        const payload = { name: domain || url, url: url };
        if (categoryId) payload.category_id = categoryId;

        const res = await fetch(`${API_URL}/information-sources`, {
            method: "POST",
            headers: { "Content-Type": "application/json", ...getAuthHeaders() },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            alert("Fuente añadida correctamente");
            cargarFuentes();
            actualizarStats();
        } else {
            const data = await res.json();
            alert(data.detail || data.mensaje || "Error al añadir fuente");
        }
    } catch(e) {
        alert("Error de conexión");
    }
}

async function cargarNotificaciones() {
    const userId = localStorage.getItem("user_id");
    const container = document.getElementById("lista-notificaciones-container");
    if (!container) return;
    const t = translations[currentLang] || translations.es;
    
    try {
        const alertsResp = await fetch(`${API_URL}/users/${userId}/alerts`, { headers: getAuthHeaders() });
        const alerts = await alertsResp.json();

        container.innerHTML = "";
        let allNotifications = [];

        for (const alert of alerts) {
            const notifResp = await fetch(`${API_URL}/users/${userId}/alerts/${alert.id}/notifications`, { headers: getAuthHeaders() });
            const notifications = await notifResp.json();
            
            notifications.forEach(n => {
                allNotifications.push({ ...n, alertName: alert.name });
            });
        }

        // Ordenar por fecha: más recientes primero
        allNotifications.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));

        if (allNotifications.length > 0) {
            allNotifications.forEach(n => {
                const node = document.importNode(document.getElementById("tpl-notificacion").content, true);
                node.querySelector(".notif-asunto").innerText = n.alertName;
                // Buscamos la métrica correcta por nombre
                const total = n.metrics.find(m => m.name === "noticias_encontradas")?.value || n.metrics[0]?.value || 0;
                node.querySelector(".notif-cant").innerText = total;
                
                // Distinción visual para notificaciones leídas
                if (n.read) {
                    const card = node.querySelector(".bg-white");
                    if (card) card.classList.replace("bg-white", "bg-slate-50");
                }

                // Mostrar fecha y hora local
                const fechaStr = new Date(n.timestamp).toLocaleString('es-ES', {
                    day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'
                });
                node.querySelector(".notif-fecha").innerText = fechaStr;
                
                // Botón de eliminar notificación
                const delBtn = node.querySelector(".btn-del-notif");
                if (delBtn) {
                    delBtn.onclick = () => eliminarNotificacion(n.alert_id, n.id);
                }
                
                container.appendChild(node);
            });
        } else {
            const temp = document.getElementById("tpl-empty-state").content.cloneNode(true);
            temp.querySelector(".empty-txt").innerText = t.no_notificaciones;
            container.appendChild(temp);
        }
    } catch (e) {
        console.error("Error al cargar notificaciones", e);
    }
}

async function marcarTodasComoLeidas() {
    const userId = localStorage.getItem("user_id");
    if (!confirm("¿Deseas marcar todas las notificaciones como leídas?")) return;
    
    try {
        const alertsResp = await fetch(`${API_URL}/users/${userId}/alerts`, { headers: getAuthHeaders() });
        const alerts = await alertsResp.json();

        for (const alert of alerts) {
            const notifResp = await fetch(`${API_URL}/users/${userId}/alerts/${alert.id}/notifications`, { headers: getAuthHeaders() });
            const notifications = await notifResp.json();
            
            for (const n of notifications) {
                if (!n.read) {
                    await fetch(`${API_URL}/users/${userId}/alerts/${alert.id}/notifications/${n.id}`, {
                        method: 'PUT',
                        headers: { "Content-Type": "application/json", ...getAuthHeaders() },
                        body: JSON.stringify({ read: true })
                    });
                }
            }
        }
        cargarNotificaciones();
    } catch (e) {
        console.error("Error al marcar todas como leídas", e);
    }
}

async function eliminarNotificacion(alertId, notifId) {
    const userId = localStorage.getItem("user_id");
    try {
        const res = await fetch(`${API_URL}/users/${userId}/alerts/${alertId}/notifications/${notifId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });
        if (res.ok) {
            cargarNotificaciones();
        }
    } catch (e) {
        console.error("Error al borrar notificación", e);
    }
}

async function buscarNoticias() {
    const q = (document.getElementById("noticias-search")?.value || "").trim();
    const categoria = document.getElementById("filter-category")?.value || "";
    const container = document.getElementById("lista-noticias-container");
    const countEl = document.getElementById("noticias-count");
    if (!container) return;
    const t = translations[currentLang] || translations.es;

    container.innerHTML = "";
    const loading = document.getElementById("tpl-loading").content.cloneNode(true);
    loading.querySelector(".loading-text").innerText = t.buscando;
    container.appendChild(loading);

    try {
        const params = new URLSearchParams();
        if (q) params.append("q", q);
        if (categoria) params.append("categoria", categoria);

        const res = await fetch(`${API_URL}/noticias?${params.toString()}`, { headers: getAuthHeaders() });
        const noticias = await res.json();

        if (countEl) countEl.innerText = `${noticias.length} ${noticias.length !== 1 ? (t.results || 'results') : (t.result || 'result')}`;

        if (!noticias.length) {
            container.innerHTML = "";
            const empty = document.getElementById("tpl-noticias-empty").content.cloneNode(true);
            empty.querySelector(".empty-msg").innerText = t.sin_resultados;
            container.appendChild(empty);
            return;
        }

        container.innerHTML = "";
        noticias.forEach(n => {
            const tpl = document.getElementById("tpl-noticia-card").content.cloneNode(true);
            tpl.querySelector(".noticia-titulo").innerText = n.titulo || "Sin título";
            tpl.querySelector(".noticia-resumen").innerText = n.resumen ? (n.resumen.substring(0, 150) + '...') : "";
            tpl.querySelector(".noticia-cat").innerText = n.categoria || "";
            const link = tpl.querySelector(".noticia-link");
            link.href = n.link || "#";
            container.appendChild(tpl);
        });
    } catch (e) {
        console.error("Error buscando noticias:", e);
        container.innerHTML = "";
        const err = document.getElementById("tpl-table-error").content.cloneNode(true);
        err.querySelector(".table-error-msg").innerText = t.error_conexion;
        container.appendChild(err);
    }
}

function buscarDesdeHeader(q) {
    navegar('noticias');
    const input = document.getElementById("noticias-search");
    if (input) input.value = q;
    buscarNoticias();
}

async function initCharts(metrics) {
    const ctx1 = document.getElementById('chartEvolucion')?.getContext('2d');
    const container2 = document.getElementById('d3-chart-container');
    if (!ctx1 || !container2) return;

    try {
        const categoryMetrics = metrics
            .filter(m => !m.name.startsWith("DAY_") && parseFloat(m.value) > 0)
            .sort((a, b) => b.value - a.value);

        const totalValue = categoryMetrics.reduce((acc, curr) => acc + (parseFloat(curr.value) || 0), 0) || 1;

        const colores = [
            '#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', 
            '#64748b', '#ec4899', '#06b6d4', '#f97316', '#84cc16'
        ];

        if (window.chart1) window.chart1.destroy();

        const diasContador = [0, 0, 0, 0, 0, 0, 0];
        
        // Mapeamos los datos históricos DAY_0 (Lunes) a DAY_6 (Domingo) al array de la gráfica
        metrics.forEach(m => {
            if (m.name.startsWith("DAY_")) {
                const dayIdx = parseInt(m.name.split("_")[1]);
                diasContador[dayIdx] = m.value;
            }
        });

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

        d3.select("#d3-chart-container").selectAll("*").remove();

        if (categoryMetrics.length === 0) {
            const empty = document.getElementById("tpl-noticias-empty").content.cloneNode(true);
            empty.querySelector(".empty-msg").innerText = "Sin noticias clasificadas";
            container2.appendChild(empty);
            return;
        }

        const width = container2.offsetWidth;
        const height = 250;
        const radius = Math.min(width, height) / 2 - 20;

        const svg = d3.select("#d3-chart-container")
            .append("svg")
            .attr("width", width)
            .attr("height", height)
            .append("g")
            // Desplazamos un poco a la izquierda para dejar sitio a la leyenda
            .attr("transform", `translate(${width * 0.4},${height / 2})`);

        const pie = d3.pie()
            .value(d => parseFloat(d.value) || 0)
            .sort(null);

        const arc = d3.arc()
            .innerRadius(radius * 0.45)
            .outerRadius(radius);

        const arcs = svg.selectAll(".arc")
            .data(pie(categoryMetrics))
            .enter()
            .append("path")
            .attr("class", "arc")
            .attr("fill", (d, i) => colores[i % colores.length])
            .attr("d", arc)
            .attr("stroke", "white")
            .style("stroke-width", "2px")
            .transition()
            .duration(1000)
            .attrTween("d", function(d) {
                const i = d3.interpolate({startAngle: 0, endAngle: 0}, d);
                return t => arc(i(t));
            });

        const legend = svg.selectAll(".legend")
            .data(categoryMetrics)
            .enter()
            .append("g")
            .attr("transform", (d, i) => `translate(${radius + 30}, ${-radius + 30 + i * 20})`);

        legend.append("rect")
            .attr("width", 10)
            .attr("height", 10)
            .attr("rx", 2)
            .attr("fill", (d, i) => colores[i % colores.length]);

        legend.append("text")
            .attr("x", 18)
            .attr("y", 10)
            .text(d => {
                const pct = Math.round((d.value / totalValue) * 100);
                return `${d.name.toUpperCase()} (${pct}%)`;
            })
            .attr("class", "text-[10px] font-bold fill-slate-500");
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
    if (!err) return;

    const fieldMap = {
        'first_name': 'ID de Usuario',
        'last_name': 'Nombre y Apellidos',
        'organization': 'Organización',
        'email': 'Email',
        'password': 'Contraseña',
        'username': 'Usuario'
    };

    let displayMsg = msg;

    if (typeof msg === 'object' && msg !== null) {
        const errorDetail = msg.detail || msg;
        
        if (Array.isArray(errorDetail)) {
            displayMsg = errorDetail.map(e => {
                const fieldKey = e.loc ? e.loc[e.loc.length - 1] : '';
                const fieldName = fieldMap[fieldKey] || fieldKey;
                let rawMsg = e.msg || '';

                if (rawMsg.includes('field required')) return `El campo "${fieldName}" es obligatorio`;
                if (rawMsg.includes('at least')) {
                    const match = rawMsg.match(/\d+/);
                    return `El campo "${fieldName}" debe tener al menos ${match ? match[0] : '1'} caracteres`;
                }
                if (rawMsg.includes('valid email')) return `El "${fieldName}" no es válido`;
                
                return `${fieldName}: ${rawMsg}`;
            }).join(". ");
        } else if (typeof errorDetail === 'string') {
            displayMsg = errorDetail;
        } else if (msg.error) {
            displayMsg = msg.error;
        } else {
            displayMsg = JSON.stringify(msg);
        }
    }

    err.innerText = displayMsg || "Error desconocido";
    err.classList.remove("hidden");
    setTimeout(() => err.classList.add("hidden"), 5000);
}

function actualizarFecha() {
    const d = new Date();
    const options = { day: 'numeric', month: 'long', year: 'numeric' };
    const el = document.getElementById("display-fecha");
    if (el) el.innerText = d.toLocaleDateString('es-ES', options).toUpperCase();
}

async function actualizarResumenPeriodico() {
    const userId = localStorage.getItem("user_id");
    if (!userId) return;
    
    try {
        // Actualizamos las notificaciones si el usuario está en esa vista
        const activeView = document.querySelector('section:not(.hidden)')?.id;
        if (activeView === 'view-notificaciones') {
            await cargarNotificaciones();
        }
        // Actualizamos stats si está en el dashboard
        if (activeView === 'view-dashboard') {
            await actualizarStats();
        }
    } catch (e) {
        console.warn("Error en refresco periódico:", e);
    }
}

async function cargarCategoriasDinamicas() {
    try {
        const res = await fetch(`${API_URL}/categories`, { headers: getAuthHeaders() });
        const data = await res.json();
        
        // Actualizamos el cache global para la resolución de nombres
        CATEGORIES_CACHE = {};
        (data || []).forEach(c => { CATEGORIES_CACHE[c.id] = c.name; });

        const t = translations[currentLang] || translations.es;
        // Mantenemos el ID real (integer) para la lógica y el code para la UI
        const categorias = (data || []).map(c => ({
            id: c.id,
            code: c.code,
            label: c.name
        }));

        const alertCategorySelect = document.getElementById("alert-category");
        const tplOpt = document.getElementById("tpl-option");

        if (alertCategorySelect) {
            alertCategorySelect.innerHTML = '';
            categorias.forEach(cat => {
                const opt = tplOpt.content.cloneNode(true).querySelector("option");
                opt.value = cat.code; // El select de alertas usa el código IPTC (string)
                opt.innerText = cat.label;
                alertCategorySelect.appendChild(opt);
            });

            // Población de unidades de frecuencia dinámicas
            const alertFreqUnitSelect = document.getElementById("alert-frequency-unit");
            if (alertFreqUnitSelect) {
                alertFreqUnitSelect.innerHTML = '';
                const unidades = [
                    { id: 'MINUTES', label: t.unidades.MINUTES },
                    { id: 'HOURS', label: t.unidades.HOURS },
                    { id: 'DAYS', label: t.unidades.DAYS },
                    { id: 'WEEKS', label: t.unidades.WEEKS }
                ];
                unidades.forEach(unit => {
                    const opt = tplOpt.content.cloneNode(true).querySelector("option");
                    opt.value = unit.id;
                    opt.innerText = unit.label;
                    alertFreqUnitSelect.appendChild(opt);
                });
            }
        }
        
        // Forzamos traducción de elementos que acaban de crearse dinámicamente
        applyTranslations();

        // Rellenar filtro de búsqueda de noticias
        const noticiasFilterSelect = document.getElementById("filter-category");
        if (noticiasFilterSelect) {
            const defaultOpt = noticiasFilterSelect.querySelector("option[value='']");
            noticiasFilterSelect.innerHTML = '';
            if (defaultOpt) noticiasFilterSelect.appendChild(defaultOpt.cloneNode(true));
            categorias.forEach(cat => {
                const opt = tplOpt.content.cloneNode(true).querySelector("option");
                opt.value = cat.label;
                opt.innerText = cat.label;
                noticiasFilterSelect.appendChild(opt);
            });
        }

        // Rellenar selector de nube de palabras
        const resumenSelect = document.getElementById("resumen-selector-categoria");
        if (resumenSelect) {
            resumenSelect.innerHTML = '';
            categorias.forEach(cat => {
                const opt = tplOpt.content.cloneNode(true).querySelector("option");
                opt.value = cat.id;
                opt.innerText = cat.label;
                resumenSelect.appendChild(opt);
            });
        }

    } catch (e) {
        console.error("Error cargando categorías dinámicas", e);
    
}
applyTranslations();
}

//Cambiar idioma

function setLanguage(lang) {
    localStorage.setItem("lang", lang);
    currentLang = lang;
    applyTranslations();
    actualizarFecha();
    cargarCategoriasDinamicas();
    cargarNubePalabras();
}



let currentLang = localStorage.getItem("lang") || "es";

const translations = {
    es: {
        dashboard: "DASHBOARD",
        resumen: "RESUMEN",
        wordcloud: "Nube de palabras",
        
        // Tablas
        status_col: "ESTADO",
        rss_col: "CANAL RSS",
        category_col: "CATEGORÍA",
        search_label: "BÚSQUEDA:",
        notifs_found_label: "NOTICIAS ENCONTRADAS:",

        //Login
        bienvenido: "BIENVENIDO",
        usuario: "USUARIO",
        contrasena: "CONTRASEÑA",
        entrar: "ENTRAR",
        no_cuenta: "¿No tienes cuenta? Regístrate",
        ya_cuenta: "¿Ya tienes cuenta? Inicia sesión",
        registro: "REGISTRO",
        usuario_id: "USUARIO (ID)",
        crear_cuenta: "CREAR CUENTA",
        recuperar_acceso: "RECUPERAR ACCESO",
        reset_texto_mail: "Introduce tu email y te enviaremos un código de recuperación",
        send_code: "Enviar código",
        tagline: "MONITORIZACIÓN INTELIGENTE",


        fuentes_rss_title: "FUENTES Y CANALES RSS",
        alertas_title: "MIS ALERTAS CONFIGURADAS",
        notificaciones_title: "CENTRO DE NOTIFICACIONES",
        noticias_title: "EXPLORADOR DE NOTICIAS",
        perfil_title: "MI PERFIL DE USUARIO",

        //Alertas
        alerts: "ALERTAS",
        crear_alerta: "+ Crear alerta",
        configurar_alerta: "CONFIGURAR ALERTA",
        frecuencia_cada: "Frecuencia: cada",
        seleccionar_fuentes: "Seleccionar fuentes",
        generando_sinonimos: "Generando sinónimos...",
        new_alert: "Nueva alerta",
        alert_name: "Nombre de la alerta",
        keywords: "Palabras clave (ej: IA, ROBÓTICA...)",
        cancel: "Cancelar",
        save_alert: "Guardar alerta",

        //Fuentes
        fuentes: "FUENTES Y RSS",
        add_source: "Añadir fuente",
        rss_channel: "CANAL RSS",
        category: "CATEGORÍA",
        active: "ACTIVO",

        //Notificaciones
        notificaciones: "NOTIFICACIONES",
        mark_read: "Marcar todas como leídas",
        //Noticias
        noticias: "NOTICIAS",
        search_news: "Buscar por palabra clave...",
        all_categories: "Todas las categorías",
        buscar: "Buscar",
        read_source: "Leer fuente →",
        result: "resultado",
        results: "resultados",
        //Perfil
        profile: "PERFIL",
        config: "Configuración de cuenta",
        nombre: "Nombre",
        apellidos: "Apellidos",
        organizacion: "Organización",
        email: "Email",
        update: "Actualizar datos",
        change_password: "Cambiar contraseña",
        delete_account: "Eliminar cuenta",
        role_assigned: "Rol asignado:",
        current_password: "Contraseña actual",
        new_password: "Nueva contraseña",
        forgot_password: "Olvidé mi contraseña",

        //Otros
        logout: "Cerrar Sesión",
        status: "Estado:",
        online: "ONLINE",
        view_profile: "Ver perfil",

        search: "BUSCAR NOTICIAS...",

        stat_fuentes: "Fuentes",
        stat_noticias: "Noticias",
        stat_alertas: "Alertas",
        stat_categorias: "Categorías",

        unidades: {
            "MINUTES": "MINUTOS",
            "HOURS": "HORAS",
            "DAYS": "DÍAS",
            "WEEKS": "SEMANAS"
        },
        search_news: "BUSCAR POR PALABRA CLAVE...",
        buscar: "Buscar",
        role_assigned: "ROL ASIGNADO:",
        status_label: "ESTADO:",
        search_label: "BÚSQUEDA:",
        notifs_found_label: "NOTICIAS ENCONTRADAS:",
        unidades_singular: { "MINUTES": "MINUTO", "HOURS": "HORA", "DAYS": "DÍA", "WEEKS": "SEMANA" },

        grafico: "Extracción de noticias por día",
        distribucion: "Distribución por categoría",
        no_alertas: "No hay alertas configuradas",
        no_notificaciones: "No hay notificaciones",
        buscando: "Buscando...",
        no_fuentes: "No hay fuentes configuradas",
        sin_resultados: "Sin resultados para esta búsqueda",
        error_conexion: "Error al conectar con el servidor",
        sin_titulo: "Sin título",
        impact_detected: "Impacto detectado",
        categorias: {
            "SALUD": "SALUD",
            "EDUCACIÓN": "EDUCACIÓN",
            "POLÍTICA": "POLÍTICA",
            "SOCIEDAD": "SOCIEDAD",
            "DEPORTE": "DEPORTE",
            "CIENCIA Y TECNOLOGÍA": "CIENCIA Y TECNOLOGÍA",
            "ECONOMÍA, NEGOCIOS Y FINANZAS": "ECONOMÍA, NEGOCIOS Y FINANZAS",
            "MEDIOAMBIENTE": "MEDIOAMBIENTE",
            "CRIMEN, LEY Y JUSTICIA": "CRIMEN, LEY Y JUSTICIA",
            "CONFLICTO, GUERRA Y PAZ": "CONFLICTO, GUERRA Y PAZ",
            "ARTES, CULTURA, ENTRETENIMIENTO Y MEDIOS": "ARTES, CULTURA, ENTRETENIMIENTO Y MEDIOS",
            "INTERÉS HUMANO": "INTERÉS HUMANO",
            "TRABAJO": "TRABAJO",
            "ESTILO DE VIDA Y OCIO": "ESTILO DE VIDA Y OCIO",
            "RELIGIÓN Y CREENCIAS": "RELIGIÓN Y CREENCIAS",
            "CLIMA Y TIEMPO": "CLIMA Y TIEMPO",
            "CATÁSTROFES Y ACCIDENTES": "CATÁSTROFES Y ACCIDENTES"
        },
        current_password: "Contraseña actual",
        new_password: "Nueva contraseña",
        forgot_password: "Olvidé mi contraseña",
        change_password: "Cambiar contraseña",
        delete_account: "Eliminar cuenta",
        update: "Actualizar Datos"
    },
    en: {
        dashboard: "DASHBOARD",

        resumen: "SUMMARY",
        wordcloud: "Word cloud",
        //Login
        bienvenido: "WELCOME",
        usuario: "USERNAME",
        contrasena: "PASSWORD",
        entrar: "LOGIN",
        no_cuenta: "Don't have an account? Sign up",
        ya_cuenta: "Already have an account? Login",
        registro: "REGISTER",
        usuario_id: "USER (ID)",
        crear_cuenta: "CREATE ACCOUNT",
        recuperar_acceso: "RECOVER ACCESS",
        reset_texto_mail: "Enter your email and we will send you a recovery code",
        send_code: "Send code",
        tagline: "INTELLIGENT MONITORING",
        //Alertas
        alerts: "ALERTS",
        crear_alerta: "+ Create alert",
        configurar_alerta: "CONFIGURE ALERT",
        fuentes_rss_title: "SOURCES & RSS CHANNELS",
        alertas_title: "MY CONFIGURED ALERTS",
        notificaciones_title: "NOTIFICATION CENTER",
        noticias_title: "NEWS EXPLORER",
        perfil_title: "MY USER PROFILE",

        // Tablas y Labels
        status_col: "STATUS",
        rss_col: "RSS CHANNEL",
        category_col: "CATEGORY",
        search_label: "SEARCH:",
        notifs_found_label: "NEWS FOUND:",

        new_alert: "New alert",
        alert_name: "Alert name",
        keywords: "Keywords (ej: IA, ROBOTICS...)",
        cancel: "Cancel",
        save_alert: "Save alert",
        frecuencia_cada: "Frequency: every",
        seleccionar_fuentes: "Select sources",
        generando_sinonimos: "Generating synonyms...",

        category: "CATEGORY",
        fuentes: "SOURCES & RSS",
        add_source: "Add source",
        rss_channel: "RSS FEED",
        category: "CATEGORY",
        active: "ACTIVE",

        notificaciones: "NOTIFICATIONS",
        mark_read: "Mark all as read",

        noticias: "NEWS",
        search_news: "Search by keyword...",
        all_categories: "All categories",
        buscar: "SEARCH",
        search: "SEARCH NEWS...",
        status_label: "STATUS:",
        online: "ONLINE",
        read_source: "Read source →",
        result: "result",
        results: "results",

        profile: "PROFILE",
        config: "Account Settings",
        nombre: "Name",
        apellidos: "Last Name",
        organizacion: "Organization",
        email: "Email",
        update: "UPDATE DATA",
        change_password: "CHANGE PASSWORD",
        delete_account: "DELETE ACCOUNT",
        role_assigned: "Assigned role:",
        current_password: "Current password",
        new_password: "New password",
        forgot_password: "Forgot password",
        view_profile: "View Profile",

        logout: "LOGOUT",
        status: "Status:",
        online: "ONLINE",
        view_profile: "View profile",
        search: "SEARCH NEWS...",

        stat_fuentes: "Sources",
        stat_noticias: "News",
        stat_alertas: "Alerts",
        stat_categorias: "Categories",

        unidades: {
            "MINUTES": "MINUTES",
            "HOURS": "HOURS",
            "DAYS": "DAYS",
            "WEEKS": "WEEKS"
        },
        unidades_singular: { "MINUTES": "MINUTE", "HOURS": "HOUR", "DAYS": "DAY", "WEEKS": "WEEK" },

        grafico: "News extraction per day",
        distribucion: "Category distribution",
        no_alertas: "No alerts configured",
        no_notificaciones: "No notifications",
        buscando: "Searching...", //Alertas
        no_fuentes: "No sources configured",
        sin_resultados: "No results found",
        error_conexion: "Error connecting to server",
        sin_titulo: "No title",
        impact_detected: "Impact detected",
        categorias: {
            "SALUD": "HEALTH",
            "EDUCACIÓN": "EDUCATION",
            "POLÍTICA": "POLITICS",
            "SOCIEDAD": "SOCIETY",
            "DEPORTE": "SPORT",
            "CIENCIA Y TECNOLOGÍA": "SCIENCE & TECHNOLOGY",
            "ECONOMÍA, NEGOCIOS Y FINANZAS": "ECONOMY, BUSINESS & FINANCE",
            "MEDIOAMBIENTE": "ENVIRONMENT",
            "CRIMEN, LEY Y JUSTICIA": "CRIME, LAW & JUSTICE",
            "CONFLICTO, GUERRA Y PAZ": "CONFLICT, WAR & PEACE",
            "ARTES, CULTURA, ENTRETENIMIENTO Y MEDIOS": "ARTS, CULTURE & MEDIA",
            "INTERÉS HUMANO": "HUMAN INTEREST",
            "TRABAJO": "LABOR",
            "ESTILO DE VIDA Y OCIO": "LIFESTYLE",
            "RELIGIÓN Y CREENCIAS": "RELIGION & BELIEFS",
            "CLIMA Y TIEMPO": "WEATHER",
            "CATÁSTROFES Y ACCIDENTES": "DISASTERS & ACCIDENTS"
        }
    }
};

function applyTranslations() {
    const t = translations[currentLang] || translations.es;

    // 1. TRADUCCIÓN AUTOMÁTICA POR ATRIBUTO data-i18n (Textos y Botones)
    document.querySelectorAll("[data-i18n]").forEach(el => {
        const key = el.getAttribute("data-i18n");
        if (t[key]) {
            // Si el elemento tiene un icono (i), lo preservamos
            const icon = el.querySelector("i");
            if (icon) {
                el.innerHTML = "";
                el.appendChild(icon);
                el.appendChild(document.createTextNode(" " + t[key]));
            } else {
                el.innerText = t[key] || key;
            }
        }
    });

    // 2. PLACEHOLDERS (Inputs)
    document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
        const key = el.getAttribute("data-i18n-placeholder");
        if (t[key]) el.placeholder = t[key] || key;
    });

    // 3. CASOS ESPECIALES (IDs específicos que no usan data-i18n)
    const search = document.getElementById("header-search");
    if (search) search.placeholder = t.search || "SEARCH...";

    const resumenView = document.getElementById("view-resumen");
    if (resumenView && !resumenView.classList.contains("hidden")) {
        fetch(`${API_URL}/stats`, { headers: getAuthHeaders() })
            .then(r => r.json())
            .then(data => {
                const metrics = ((data && data[0]?.metrics) || [])
                    .filter(m => !m.name.startsWith("DAY_"));
                actualizarCuadradosResumen(metrics);
            })
            .catch(() => {});
    }
}

//Cambiar idioma a la fecha
function actualizarFecha() {
    const d = new Date();
    const options = { day: 'numeric', month: 'long', year: 'numeric' };

    const locale = currentLang === "en" ? "en-US" : "es-ES";

    const el = document.getElementById("display-fecha");
    if (el) {
        el.innerText = d.toLocaleDateString(locale, options).toUpperCase();
    }
}