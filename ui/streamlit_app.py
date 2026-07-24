import os

import requests
import streamlit as st

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")

MODES = {
    "обычный чат": "",
    "чат с RAG": "/rag",
    "стриминг": "/stream",
}

st.set_page_config(page_title="LLMChat", page_icon="💬")
st.title("LLMChat")

if "messages" not in st.session_state:
    st.session_state.messages = []

col1, col2, col3 = st.columns(3)
with col1:
    user_id = st.text_input("user_id", value="test-user")
with col2:
    conversation_id = st.text_input("conversation_id", value="test-conv")
with col3:
    mode = st.selectbox("режим", list(MODES.keys()))

for role, content in st.session_state.messages:
    with st.chat_message(role):
        st.write(content)

text = st.chat_input("Напиши сообщение...")

if text:
    st.session_state.messages.append(("user", text))
    with st.chat_message("user"):
        st.write(text)

    path = f"/users/{user_id}/conversations/{conversation_id}/messages{MODES[mode]}"
    url = API_BASE + path

    with st.chat_message("assistant"):
        if mode == "стриминг":
            placeholder = st.empty()
            full_text = ""
            with requests.post(url, json={"content": text}, stream=True, timeout=60) as response:
                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    if line.startswith("data: "):
                        full_text += line[len("data: ") :]
                        placeholder.write(full_text)
                    elif line.startswith("event: error"):
                        full_text += " [ошибка провайдера]"
                        placeholder.write(full_text)
            st.session_state.messages.append(("assistant", full_text))
        else:
            response = requests.post(url, json={"content": text}, timeout=60)
            if response.ok:
                reply = response.json()["content"]
            else:
                reply = f"Ошибка {response.status_code}: {response.text}"
            st.write(reply)
            st.session_state.messages.append(("assistant", reply))
