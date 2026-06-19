import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv
import os
import json
import uuid
from fpdf import FPDF

# -----------------------
# CONFIG
# -----------------------

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")

st.set_page_config(page_title=" AI Chatbot", page_icon="🤖", layout="wide")

# -----------------------
# STORAGE
# -----------------------

FILE = "data/chats.json"

def load_chats():
    try:
        return json.load(open(FILE, "r"))
    except:
        return {}

def save_chats(data):
    json.dump(data, open(FILE, "w"), indent=4)

# -----------------------
# SESSION STATE
# -----------------------

if "chats" not in st.session_state:
    st.session_state.chats = load_chats()

if "current_chat" not in st.session_state:
    st.session_state.current_chat = None

if "rename_id" not in st.session_state:
    st.session_state.rename_id = None

# create first chat
if not st.session_state.chats:
    cid = str(uuid.uuid4())[:8]
    st.session_state.chats[cid] = {"title": "New Chat", "messages": []}
    st.session_state.current_chat = cid
    save_chats(st.session_state.chats)

if st.session_state.current_chat not in st.session_state.chats:
    st.session_state.current_chat = list(st.session_state.chats.keys())[0]

chat_id = st.session_state.current_chat
messages = st.session_state.chats[chat_id]["messages"]

# -----------------------
# PDF EXPORT
# -----------------------

def export_pdf(messages, title):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    pdf.cell(200, 10, txt=title, ln=True, align="C")
    pdf.ln(10)

    for m in messages:
        pdf.multi_cell(0, 10, f"{m['role']}: {m['content']}")
        pdf.ln(2)

    file = "chat.pdf"
    pdf.output(file)
    return file

# -----------------------
# SIDEBAR
# -----------------------

with st.sidebar:
    st.title("💬 Chats")

    search = st.text_input("🔍 Search")

    if st.button("➕ New Chat"):
        cid = str(uuid.uuid4())[:8]
        st.session_state.chats[cid] = {"title": "New Chat", "messages": []}
        st.session_state.current_chat = cid
        save_chats(st.session_state.chats)
        st.rerun()

    st.divider()

    for cid, chat in st.session_state.chats.items():

        if search and search.lower() not in chat["title"].lower():
            continue

        col1, col2, col3 = st.columns([4,1,1])

        with col1:
            if st.button(chat["title"], key=f"open_{cid}"):
                st.session_state.current_chat = cid
                st.rerun()

        with col2:
            if st.button("✏️", key=f"r_{cid}"):
                st.session_state.rename_id = cid

        with col3:
            if st.button("🗑", key=f"d_{cid}"):
                del st.session_state.chats[cid]

                if st.session_state.chats:
                    st.session_state.current_chat = list(st.session_state.chats.keys())[0]
                else:
                    new_id = str(uuid.uuid4())[:8]
                    st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
                    st.session_state.current_chat = new_id

                save_chats(st.session_state.chats)
                st.rerun()

    # rename box
    if st.session_state.rename_id:
        rid = st.session_state.rename_id
        new_name = st.text_input("Rename Chat", value=st.session_state.chats[rid]["title"])

        col1, col2 = st.columns(2)

        with col1:
            if st.button("Save"):
                st.session_state.chats[rid]["title"] = new_name
                save_chats(st.session_state.chats)
                st.session_state.rename_id = None
                st.rerun()

        with col2:
            if st.button("Cancel"):
                st.session_state.rename_id = None
                st.rerun()

# -----------------------
# HEADER + TOOLBAR
# -----------------------

st.title(st.session_state.chats[chat_id]["title"])

col1, col2 = st.columns([1,5])

with col1:
    if st.button("📥 Export PDF"):
        file = export_pdf(messages, st.session_state.chats[chat_id]["title"])
        with open(file, "rb") as f:
            st.download_button("Download", f, file_name="chat.pdf")

# -----------------------
# CHAT DISPLAY
# -----------------------

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# -----------------------
# INPUT
# -----------------------

user_input = st.chat_input("Message AI...")

if user_input:

    messages.append({"role": "user", "content": user_input})

    context = "\n".join([f"{m['role']}: {m['content']}" for m in messages[-12:]])

    prompt = f"""
You are a helpful AI assistant.
Reply naturally and clearly.

Conversation:
{context}
"""

    with st.chat_message("assistant"):
        response = model.generate_content(prompt)
        reply = response.text
        st.markdown(reply)

    messages.append({"role": "assistant", "content": reply})

    st.session_state.chats[chat_id]["messages"] = messages
    save_chats(st.session_state.chats)

    st.rerun()