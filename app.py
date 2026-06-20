import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv
import os
from supabase_client import supabase
from auth import login, signup, get_user, logout

# -----------------------
# CONFIG
# -----------------------
load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")

st.set_page_config(page_title="AI Chatbot SaaS", page_icon="🤖", layout="wide")

# -----------------------
# SESSION INIT
# -----------------------
if "user" not in st.session_state:
    st.session_state.user = None

if "current_chat" not in st.session_state:
    st.session_state.current_chat = None

# -----------------------
# AUTH UI
# -----------------------
if not st.session_state.user:

    st.title("🤖 AI Chatbot Login")

    tab1, tab2 = st.tabs(["Login", "Sign Up"])

    with tab1:
        email = st.text_input("Email", key="login_email")

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", key="login_btn"):
            try:
                res = login(email, password)

                if res and res.user:
                    st.session_state["user"] = res.user
                    st.success("Login successful")
                    st.rerun()
                else:
                    st.error("Invalid credentials")

            except Exception as e:
                st.error(str(e))

    with tab2:
        email = st.text_input("Email", key="signup_email")

        password = st.text_input(
            "Password",
            type="password",
            key="signup_password"
        )

        if st.button("Sign Up", key="signup_btn"):
            try:
                signup(email, password)
                st.success("Check your email for verification")
            except Exception as e:
                st.error(str(e))

    st.stop()
# -----------------------
# USER ID
# -----------------------
user = st.session_state.get("user")

if user is None:
    st.warning("Session expired. Please login again.")
    st.session_state.clear()
    st.stop()

user_id = user.id
# -----------------------
# DB FUNCTIONS
# -----------------------
def get_chats():
    return supabase.table("chats") \
        .select("*") \
        .eq("user_id", user_id) \
        .order("id", desc=True) \
        .execute().data


def create_chat():
    res = supabase.table("chats").insert({
        "user_id": user_id,
        "title": "New Chat"
    }).execute()
    return res.data[0]


def delete_chat(chat_id):
    supabase.table("messages").delete().eq("chat_id", chat_id).execute()
    supabase.table("chats").delete().eq("id", chat_id).execute()


def rename_chat(chat_id, title):
    supabase.table("chats").update({"title": title}).eq("id", chat_id).execute()


def get_messages(chat_id):
    return supabase.table("messages") \
        .select("*") \
        .eq("chat_id", chat_id) \
        .order("created_at", desc=False) \
        .execute().data


def save_message(chat_id, role, content):
    supabase.table("messages").insert({
        "chat_id": chat_id,
        "user_id": user_id,
        "role": role,
        "content": content
    }).execute()

# -----------------------
# SIDEBAR
# -----------------------
with st.sidebar:
    st.title("💬 Chats")

    if st.button("➕ New Chat"):
        chat = create_chat()
        st.session_state.current_chat = chat["id"]
        st.rerun()

    if st.button("🚪 Logout"):
        logout()
        st.session_state.user = None
        st.rerun()

    st.divider()

    if "rename_chat" not in st.session_state:
        st.session_state.rename_chat = None

    chats = get_chats()

    for chat in chats:

        col1, col2, col3 = st.columns([4, 1, 1])

        with col1:
            if st.button(chat["title"], key=f"open_{chat['id']}"):
                st.session_state.current_chat = chat["id"]
                st.rerun()

        with col2:
            if st.button("✏️", key=f"rename_{chat['id']}"):
                st.session_state.rename_chat = chat["id"]

        with col3:
            if st.button("🗑", key=f"del_{chat['id']}"):
                delete_chat(chat["id"])
                st.rerun()

        # 👇 IMPORTANT: rename box loop ke andar
        if st.session_state.rename_chat == chat["id"]:
            new_title = st.text_input(
                "Rename chat",
                value=chat["title"],
                key=f"title_{chat['id']}"
            )

            if st.button("Save", key=f"save_{chat['id']}"):
                rename_chat(chat["id"], new_title)
                st.session_state.rename_chat = None
                st.rerun()

# -----------------------
# ACTIVE CHAT
# -----------------------
if not st.session_state.current_chat:
    chats = get_chats()
    if chats:
        st.session_state.current_chat = chats[0]["id"]
    else:
        new = create_chat()
        st.session_state.current_chat = new["id"]

chat_id = st.session_state.current_chat

# -----------------------
# MESSAGES
# -----------------------
messages = get_messages(chat_id)
st.title("AI Chatbot")

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# -----------------------
# INPUT
# -----------------------
user_input = st.chat_input("Message AI...")

if user_input:

    save_message(chat_id, "user", user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = model.generate_content(user_input)
            reply = response.text
            st.markdown(reply)

    save_message(chat_id, "assistant", reply)

    st.rerun()