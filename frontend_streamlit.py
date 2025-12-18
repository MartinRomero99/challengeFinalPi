"""
TecnoClima AI - Interfaz Streamlit
Ejecutar con: streamlit run frontend_streamlit.py
"""

import streamlit as st
import requests
from datetime import datetime

# Configuración de la página
st.set_page_config(
    page_title="TecnoClima AI",
    page_icon="🔧",
    layout="centered"
)

# URL del backend
API_URL = "http://127.0.0.1:8000/ask"

# Título
st.title("🔧 TecnoClima AI")
st.caption("Asistente técnico HVAC")

# Inicializar historial de chat
if "messages" not in st.session_state:
    st.session_state.messages = []

# Mostrar historial de mensajes
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        # Mostrar metadata si existe
        if "metadata" in message and message["metadata"]:
            meta = message["metadata"]
            with st.expander("📊 Detalles", expanded=False):
                if meta.get("grounded") is not None:
                    status = "✅ Fundamentado" if meta["grounded"] else "⚠️ Baja fundamentación"
                    st.text(status)
                
                if meta.get("source"):
                    st.text(f"Fuente: {meta['source']}")
                
                if meta.get("similarity_score"):
                    st.text(f"Similitud: {meta['similarity_score']:.2%}")
                
                if meta.get("sources") and len(meta["sources"]) > 0:
                    st.text("Documentos:")
                    for src in meta["sources"][:2]:
                        st.text(f"  • {src['filename']} (pág. {src['page_range']})")

# Input del usuario
if prompt := st.chat_input("Escribí tu consulta técnica..."):
    # Agregar mensaje del usuario
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Mostrar mensaje del asistente con spinner
    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            try:
                # Hacer request al backend
                response = requests.post(
                    API_URL,
                    json={"question": prompt},
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    answer = data.get("answer", "Error: Sin respuesta del servidor")
                    
                    # Mostrar respuesta
                    st.markdown(answer)
                    
                    # Preparar metadata
                    metadata = {
                        "grounded": data.get("grounded"),
                        "source": data.get("source"),
                        "similarity_score": data.get("similarity_score"),
                        "sources": data.get("sources", [])
                    }
                    
                    # Mostrar metadata
                    if metadata.get("grounded") is not None or metadata.get("source"):
                        with st.expander("📊 Detalles", expanded=False):
                            if metadata.get("grounded") is not None:
                                status = "✅ Fundamentado" if metadata["grounded"] else "⚠️ Baja fundamentación"
                                st.text(status)
                            
                            if metadata.get("source"):
                                st.text(f"Fuente: {metadata['source']}")
                            
                            if metadata.get("similarity_score"):
                                st.text(f"Similitud: {metadata['similarity_score']:.2%}")
                            
                            if metadata.get("sources") and len(metadata["sources"]) > 0:
                                st.text("Documentos:")
                                for src in metadata["sources"][:2]:
                                    st.text(f"  • {src['filename']} (pág. {src['page_range']})")
                    
                    # Guardar en historial
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "metadata": metadata
                    })
                    
                else:
                    error_msg = f"Error del servidor: {response.status_code}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })
                    
            except requests.exceptions.ConnectionError:
                error_msg = "❌ No se pudo conectar al servidor. Asegúrate de que el backend esté corriendo en http://127.0.0.1:8000"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })
                
            except requests.exceptions.Timeout:
                error_msg = "⏱️ Timeout: El servidor tardó demasiado en responder"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })
                
            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

# Sidebar con info
with st.sidebar:
    st.header("ℹ️ Información")
    st.write("**TecnoClima AI** es un asistente técnico especializado en sistemas HVAC.")
    
    st.divider()
    
    st.subheader("📝 Funciones")
    st.write("- Consultas técnicas sobre aires acondicionados")
    st.write("- Diagnóstico de fallas")
    st.write("- Normas de instalación")
    st.write("- Procedimientos de mantenimiento")
    
    st.divider()
    
    # Botón para limpiar chat
    if st.button("🗑️ Limpiar chat"):
        st.session_state.messages = []
        st.rerun()
    
    st.divider()
    
    # Estado del backend
    try:
        health = requests.get("http://127.0.0.1:8000/health", timeout=2)
        if health.status_code == 200:
            st.success("✅ Backend conectado")
            data = health.json()
            st.caption(f"📚 Documentos: {data.get('documents_loaded', 0)}")
        else:
            st.error("⚠️ Backend con problemas")
    except:
        st.error("❌ Backend desconectado")