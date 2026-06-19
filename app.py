import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv
import os
import json
import uuid

# -------------------------
# Load Environment
# -------------------------

load_dotenv()

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel(
    "gemini-2.5-flash"
)

# -------------------------
# Load System Prompt
# -------------------------

with open(
    "prompts/system_prompt.txt",
    "r",
    encoding="utf-8"
) as file:

    SYSTEM_PROMPT = file.read()

# -------------------------
# Chat Storage
# -------------------------

CHAT_FILE = "data/chats.json"

def load_chats():

    try:

        with open(
            CHAT_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except:

        return {
            "default": {
                "title": "New Chat",
                "messages": []
            }
        }

def save_chats(chats):

    with open(
        CHAT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chats,
            file,
            indent=4
        )

# -------------------------
# Session State
# -------------------------

if "chats" not in st.session_state:

    st.session_state.chats = load_chats()

if "current_chat" not in st.session_state:

    st.session_state.current_chat = "default"

# -------------------------
# Page
# -------------------------

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖"
)

st.title("🤖 AI Chatbot")

# -------------------------
# Sidebar
# -------------------------

with st.sidebar:

    st.header("Chats")

    if st.button("➕ New Chat"):

        chat_id = str(
            uuid.uuid4()
        )[:8]

        st.session_state.chats[chat_id] = {
            "title": "New Chat",
            "messages": []
        }

        st.session_state.current_chat = chat_id

        save_chats(
            st.session_state.chats
        )

        st.rerun()

    st.divider()

    for chat_id, chat in st.session_state.chats.items():

        if st.button(
            chat["title"],
            key=chat_id
        ):

            st.session_state.current_chat = chat_id

            st.rerun()

# -------------------------
# Current Chat
# -------------------------

chat_id = st.session_state.current_chat

messages = st.session_state.chats[
    chat_id
]["messages"]

# -------------------------
# Display Messages
# -------------------------

for msg in messages:

    with st.chat_message(
        msg["role"]
    ):

        st.write(
            msg["content"]
        )

# -------------------------
# User Input
# -------------------------

user_input = st.chat_input(
    "Type your message..."
)

if user_input:

    messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    recent_messages = messages[-5:]

    conversation = ""

    for msg in recent_messages:

        conversation += (
            f"{msg['role']}: "
            f"{msg['content']}\n"
        )

    prompt = f"""
{SYSTEM_PROMPT}

Conversation:
{conversation}
"""

    try:

        response = model.generate_content(
            prompt
        )

        bot_reply = response.text

    except Exception:

        bot_reply = """
⚠️ API limit reached.

Please try again later.
"""

    messages.append(
        {
            "role": "assistant",
            "content": bot_reply
        }
    )

    # Auto rename first chat message

    if (
        st.session_state.chats[chat_id]["title"]
        == "New Chat"
    ):

        st.session_state.chats[chat_id][
            "title"
        ] = user_input[:25]

    st.session_state.chats[
        chat_id
    ]["messages"] = messages

    save_chats(
        st.session_state.chats
    )

    st.rerun()