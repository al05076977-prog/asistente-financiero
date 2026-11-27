import os
import time
import requests
import streamlit as st

# ---------- Configuración ----------
st.set_page_config(page_title="Asistente Financiero", page_icon="💰", layout="centered")

def obtener_api_url():
    # En Streamlit Cloud se lee de Secrets; en local, de una variable de entorno
    try:
        url = st.secrets["API_URL"]
    except Exception:
        url = os.getenv("API_URL", "http://localhost:5000")
    return url.rstrip("/")

API_URL = obtener_api_url()
TAMANO_MAX_MB = 5

DESCRIPCION_REGLAS = {
    "R1": "Sin entrada",
    "R2": "Solo texto",
    "R3": "Solo imagen (confiable)",
    "R4": "Solo imagen (dudosa)",
    "R5": "Texto + imagen con respuesta combinada",
    "R6": "Texto + imagen sin combinación",
    "R7": "Texto + imagen dudosa",
    "R8": "Saludo/ayuda + imagen",
    "R9": "Error al procesar",
}

# ---------- Comunicación con la API ----------
def revisar_api():
    try:
        r = requests.get(f"{API_URL}/salud", timeout=5)
        return r.status_code == 200
    except requests.exceptions.RequestException:
        return False

def consultar_agente(texto, archivo):
    files = None
    if archivo is not None:
        files = {"imagen": (archivo.name, archivo.getvalue(), archivo.type)}
    inicio = time.time()
    r = requests.post(f"{API_URL}/agente", data={"texto": texto}, files=files, timeout=60)
    r.raise_for_status()
    datos = r.json()
    datos["latencia"] = time.time() - inicio
    return datos

# ---------- Barra lateral ----------
with st.sidebar:
    st.header("💰 Asistente Financiero")
    st.write("Pregúntame sobre ahorro, crédito, CAT, CETES, inflación, fraude y más. "
             "También puedes subir una foto de un billete, moneda, tarjeta, alcancía, "
             "banco, cartera o reporte financiero.")
    if revisar_api():
        st.success("Servicio en línea ✅")
    else:
        st.error("Servicio no disponible ❌")
    if st.button("🗑️ Limpiar conversación", type="secondary"):
        st.session_state.mensajes = []
        st.rerun()

# ---------- Encabezado y avisos ----------
st.title("Asistente de Educación Financiera")
st.info("Este asistente ofrece información educativa general. "
        "No sustituye la asesoría de un profesional financiero.")

if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

# ---------- Historial ----------
for m in st.session_state.mensajes:
    with st.chat_message(m["rol"]):
        if m.get("texto"):
            st.write(m["texto"])
        if m.get("imagen"):
            st.image(m["imagen"], width=200)
        if m.get("detalles"):
            d = m["detalles"]
            with st.expander("🔍 Detalles del análisis"):
                st.write(f"**Regla aplicada:** {d['regla']} – {DESCRIPCION_REGLAS.get(d['regla'], '')}")
                st.write(f"**Intención detectada:** {d.get('intencion') or '—'}")
                st.write(f"**Clase de la imagen:** {d.get('clase') or '—'}")
                if d.get("confianza") is not None:
                    st.write(f"**Confianza visual:** {d['confianza']:.0%}")
                    st.progress(min(max(d["confianza"], 0.0), 1.0))
                st.caption(f"Tiempo de respuesta: {d['latencia']:.2f} s")

# ---------- Formulario de entrada ----------
with st.form("entrada", clear_on_submit=True):
    texto = st.text_input("Escribe tu pregunta", placeholder="Ej. ¿Qué es el CAT?")
    archivo = st.file_uploader("Sube una foto (opcional)", type=["jpg", "jpeg", "png"])
    st.caption("⚠️ No subas imágenes con números de tarjeta, CVV o datos personales visibles. "
               "Las imágenes no se almacenan.")
    enviar = st.form_submit_button("Enviar")

if enviar:
    texto = texto.strip()
    if not texto and archivo is None:
        st.warning("Escribe una pregunta o sube una foto para comenzar.")
    elif archivo is not None and archivo.size > TAMANO_MAX_MB * 1024 * 1024:
        st.warning(f"La imagen pesa más de {TAMANO_MAX_MB} MB. Sube una más ligera.")
    else:
        st.session_state.mensajes.append({
            "rol": "user",
            "texto": texto,
            "imagen": archivo.getvalue() if archivo else None,
        })
        try:
            with st.spinner("Analizando..."):
                datos = consultar_agente(texto, archivo)
            st.session_state.mensajes.append({
                "rol": "assistant", "texto": datos["respuesta"], "detalles": datos})
        except requests.exceptions.Timeout:
            st.session_state.mensajes.append({"rol": "assistant",
                "texto": "El servicio tardó demasiado en responder. Intenta de nuevo."})
        except requests.exceptions.ConnectionError:
            st.session_state.mensajes.append({"rol": "assistant",
                "texto": "No me pude conectar con el servicio. Puede estar apagado."})
        except Exception:
            st.session_state.mensajes.append({"rol": "assistant",
                "texto": "Ocurrió un problema inesperado. Intenta de nuevo más tarde."})
        st.rerun()
