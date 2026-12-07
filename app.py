import streamlit as st

st.set_page_config(page_title="AgenteSV", page_icon="🤖")

st.title("🤖 AgenteSV")
st.write("¡Si ves esto, tu app funciona!")

nombre = st.text_input("¿Cómo te llamas?")

if st.button("Saludar"):
    if nombre:
        st.success(f"¡Hola {nombre}! Bienvenido a AgenteSV 🇸🇻")
    else:
        st.warning("Por favor escribe tu nombre")
