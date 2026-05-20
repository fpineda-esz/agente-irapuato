import time
import streamlit as st
import os
from dotenv import load_dotenv

# --- IMPORTAMOS NUESTROS MÓDULOS ---
from auditoria import guardar_log
from motor_ia import crear_agente

# 1. Configuración de la página
st.set_page_config(page_title="🍓 Agente Irapuato", page_icon="🍓", layout="centered")

# --- CSS VISUAL ---
# --- DISEÑO INSTITUCIONAL ---
st.markdown("""
<style>
    /* 1. Fondo general blanco y texto gris oscuro */
    .stApp {
        background-color: #FFFFFF;
        color: #333333;
    }
    
    /* 2. Barra superior decorativa para Irapuato (Azul Marino y Fresa) */
    header[data-testid="stHeader"] {
        background: linear-gradient(to right, #1a237e 50%, #c2185b 50%);
        height: 6px !important;
    }

    /* 3. Estilo de las burbujas de chat (más limpias y formales) */
    [data-testid="stChatMessage"] {
        background-color: #F8F9FA !important;
        border-radius: 8px;
        border: 1px solid #E9ECEF;
        padding: 15px;
        margin-bottom: 10px;
        color: #333333 !important;
    }
    
    [data-testid="stChatMessage"] * {
        color: #333333 !important;
    }
    
    /* 4. Botones de acción en Azul Marino Institucional */
    .stButton>button {
        background-color: #1a237e; /* Azul Marino */
        color: white;
        border-radius: 6px;
        border: none;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    /* Efecto al pasar el mouse sobre los botones (Tono Fresa) */
    .stButton>button:hover {
        background-color: #c2185b; /* Fresa */
        color: white;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    /* 5. Cajas de texto (inputs) con bordes más suaves */
    .stTextInput>div>div>input {
        border-radius: 6px;
        border: 1px solid #CED4DA;
    }
    
    /* 6. VERDADERO BOTÓN FLOTANTE CIRCULAR (Irapuato) */
    .btn-flotante {
        position: fixed;
        bottom: 90px;
        right: 20px;
        background-color: #c2185b; /* Rojo Fresa */
        color: white !important;
        border-radius: 50%;
        width: 55px;
        height: 55px;
        display: flex;
        justify-content: center;
        align-items: center;
        font-size: 26px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        text-decoration: none;
        z-index: 9999;
        transition: transform 0.2s ease, background-color 0.2s ease;
    }
    
    .btn-flotante:hover {
        transform: scale(1.1);
        background-color: #8c0032; /* Guinda oscuro */
    }

    /* Ocultar elementos de Streamlit para producción */
    [data-testid="stToolbar"] {visibility: hidden !important;}
    footer {visibility: hidden !important;}
    #MainMenu {visibility: hidden !important;}
    [data-testid="stViewerBadge"] {display: none !important;}
    [data-testid="stAppDeployButton"] {display: none !important;}
</style>
            
<a href="javascript:window.location.reload();" target="_self" class="btn-flotante" title="Reiniciar Chat">🔄</a>

""", unsafe_allow_html=True)
# ------------------------------------

# --- INTERFAZ ---
st.title("🍓 Agente de Trámites de Irapuato")

st.markdown("Hola, soy tu agente virtual del municipio de Irapuato. Estoy aquí para guiarte de forma clara y rápida en cualquier trámite o servicio que necesites realizar.")

# --- INICIALIZACIÓN DE MEMORIA Y AGENTE ---
if "mensajes" not in st.session_state:
    st.session_state.mensajes = []

if "agente" not in st.session_state:
    with st.spinner("Despertando al Agente de Irapuato..."): # Cambiamos también este texto
        st.session_state.agente = crear_agente()

# --- BOTONES DE OPCIÓN RÁPIDA (Solo aparecen si el chat está vacío) ---
if len(st.session_state.mensajes) == 0:
    st.markdown("💡 **Puedes escribir tu duda abajo o elegir una opción rápida:**")
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📝 ¿Cómo obtengo mi trámite de Permiso de Uso de Suelo?"):
            st.session_state.mensajes.append({"rol": "user", "contenido": "¿Cómo tramito mi Permiso de Uso de Suelo?"})
            st.rerun()

    with col2:
        if st.button("🏢 ¿Qué necesito para el Permiso de Construcción?"):
            st.session_state.mensajes.append({"rol": "user", "contenido": "Requisitos para Permiso de Construcción"})
            st.rerun()
            
    st.markdown("---")

# --- HISTORIAL DE CHAT ---
for i, mensaje in enumerate(st.session_state.mensajes):
    with st.chat_message(mensaje["rol"]):
        if mensaje["rol"] == "user":
            st.markdown(f"<span class='marca-ciudadano'></span> {mensaje['contenido']}", unsafe_allow_html=True)
        else:
            st.markdown(f"<span class='marca-agente'></span> {mensaje['contenido']}", unsafe_allow_html=True)
            valoracion = st.feedback("thumbs", key=f"feedback_{i}")
            if valoracion is not None:
                st.caption("¡Gracias por tu retroalimentación!" if valoracion == 1 else "Gracias por avisar. Tomaremos nota.")

# --- CAJA DE TEXTO PARA EL USUARIO ---
pregunta_usuario = st.chat_input("Escribe tu duda o proyecto aquí...")

# 1. Si el usuario escribe algo en la caja, lo guardamos y recargamos
if pregunta_usuario:
    st.session_state.mensajes.append({"rol": "user", "contenido": pregunta_usuario})
    st.rerun()

# --- LÓGICA DE RESPUESTA DEL AGENTE ---
# 2. Si hay mensajes en el chat y el ÚLTIMO mensaje es del usuario, el Agente debe responder
if len(st.session_state.mensajes) > 0 and st.session_state.mensajes[-1]["rol"] == "user":
    pregunta_a_responder = st.session_state.mensajes[-1]["contenido"]
    
    with st.chat_message("assistant"):
        with st.spinner("Analizando tu caso en los reglamentos..."):
            if st.session_state.agente:
                # --- AJUSTE DE MEMORIA CORTA ---
                ultimos_mensajes = st.session_state.mensajes[-4:]
                historial_corto = "\n".join([f"{m['rol']}: {m['contenido']}" for m in ultimos_mensajes])
                
                # --- RUTINA DE REINTENTO AUTOMÁTICO SILENCIOSO ---
                max_intentos = 3
                for intento in range(max_intentos):
                    try:
                        respuesta = st.session_state.agente.invoke({
                            "question": pregunta_a_responder, 
                            "chat_history": historial_corto
                        })
                        break
                    except Exception as e:
                        print(f"🔥 ERROR OCULTO: {e}")
                        if intento < max_intentos - 1:
                            import time # Lo importamos directo aquí por seguridad
                            time.sleep(2)
                            continue
                        else:
                            respuesta = "El sistema de consulta está experimentando una demora inusual. Por favor, intenta de nuevo."
            else:
                respuesta = "Aún no tengo conexión con la base de datos."
            
            st.markdown(f"<span class='marca-agente'></span> {respuesta}", unsafe_allow_html=True)
            
    # Guardamos la respuesta final en la memoria
    st.session_state.mensajes.append({"rol": "assistant", "contenido": respuesta})
    
    # Mandamos llamar nuestra función de auditoria (si existe)
    try:
        guardar_log(pregunta_a_responder, respuesta) 
    except Exception:
        pass
        
    st.rerun()
