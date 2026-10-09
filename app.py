import smtplib
from email.mime.text import MIMEText

import streamlit as st
from google import genai
from google.genai import types

from prompts import SYSTEM_PROMPT, SUMMARY_REQUEST_PROMPT, WELCOME_MESSAGE_TEMPLATE

MODEL_NAME = "gemini-3.5-flash"
st.set_page_config(page_title="ResumeFix", page_icon="📄")

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --accent:#6366F1; --accent2:#A855F7; --card:#121829; --line:rgba(255,255,255,.08); --muted:#9CA3AF; }

.stApp { background: radial-gradient(900px 480px at 50% -8%, rgba(99,102,241,.28), transparent 70%), #0B0F1A; }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 780px; padding-top: 3.5rem; padding-bottom: 6rem; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent; }

.stApp, h1, h2, h3, h4, p, label, input, textarea, .stButton button { font-family: 'Inter', sans-serif; }
h1 {
    font-weight: 800; font-size: 2.8rem; letter-spacing: -0.03em;
    background: linear-gradient(90deg, #FFFFFF, #C7D2FE 60%, #A5B4FC);
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
}
[data-testid="stCaptionContainer"] { color: var(--muted); }

[data-testid="stForm"] {
    background: var(--card); border: 1px solid var(--line); border-radius: 20px;
    padding: 1.75rem; box-shadow: 0 20px 60px rgba(0,0,0,.45);
}
[data-baseweb="input"] { background: #0E1424; border: 1px solid var(--line); border-radius: 12px; }
[data-baseweb="input"] input { background: transparent; }

.stButton > button, [data-testid="stFormSubmitButton"] > button {
    border: none; border-radius: 12px; padding: .6rem 1.5rem; font-weight: 600;
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    box-shadow: 0 8px 24px rgba(99,102,241,.35);
    transition: transform .15s, box-shadow .15s;
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p { color: #fff; }
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
    transform: translateY(-1px); box-shadow: 0 12px 30px rgba(168,85,247,.4);
}

[data-testid="stChatMessage"] {
    background: var(--card); border: 1px solid var(--line); border-radius: 16px;
    padding: 1rem 1.25rem; margin-bottom: .75rem;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: rgba(99,102,241,.14); border-color: rgba(99,102,241,.35);
}
[data-testid="stChatInput"] { border-radius: 16px; }
[data-testid="stSidebar"] { background: #0E1424; border-right: 1px solid var(--line); }
</style>
"""
st.html(CUSTOM_CSS)
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
GMAIL_ADDRESS = st.secrets["GMAIL_ADDRESS"]
GMAIL_APP_PASSWORD = st.secrets["GMAIL_APP_PASSWORD"]


@st.cache_resource
def get_gemini_client():
    return genai.Client(api_key=GEMINI_API_KEY)


gemini_client = get_gemini_client()

if "onboarded" not in st.session_state:
    st.title("ResumeFix")
    st.caption("Upload your resume. Get 3 fixes. Email yourself the results.")

    with st.form("onboarding_form"):
        name = st.text_input("Your name")
        email = st.text_input("Your email address", placeholder="you@example.com")
        submitted = st.form_submit_button("Let's go 🚀")

    if submitted:
        if not name.strip() or "@" not in email:
            st.warning("Please enter your name and a valid email.")
        else:
            st.session_state.name = name.strip()
            st.session_state.email = email.strip()
            st.session_state.chat = gemini_client.chats.create(
                model=MODEL_NAME,
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            )
            st.session_state.messages = []
            st.session_state.onboarded = True
            st.rerun()
    st.stop()

def render_message(message):
    with st.chat_message(message["role"]):
        st.write(message["content"])


def add_message(role, content):
    st.session_state.messages.append({"role": role, "content": content})
    render_message(st.session_state.messages[-1])


def ask_gemini(parts):
    try:
        return st.session_state.chat.send_message(parts).text
    except Exception as error:
        return f"Sorry, something went wrong: {error}"


st.title("📄 ResumeFix")
st.caption(f"Logged in as {st.session_state.name} - fixes go to {st.session_state.email}")

if not st.session_state.messages:
    add_message("assistant", WELCOME_MESSAGE_TEMPLATE.format(name=st.session_state.name))
else:
    for message in st.session_state.messages:
        render_message(message)

user_input = st.chat_input(
    "Attach your resume (PDF or image), or ask a question",
    accept_file=True,
    file_type=["pdf", "jpg", "jpeg", "png"],
)

if user_input:
    parts = []
    if user_input.files:
        resume = user_input.files[0]
        parts.append(types.Part.from_bytes(data=resume.getvalue(), mime_type=resume.type))
        add_message("user", f"📎 {resume.name}")
    if user_input.text:
        parts.append(user_input.text)
        add_message("user", user_input.text)
    elif user_input.files:
        parts.append("Please review this resume.")

    with st.spinner("Reviewing your resume..."):
        answer = ask_gemini(parts)
    add_message("assistant", answer)

st.sidebar.markdown("### ResumeFix")
st.sidebar.caption("AI resume reviewer · 3 fixes, straight to your inbox")
st.sidebar.divider()

def send_email(to_address, body):
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "Your ResumeFix feedback"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = to_address
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.send_message(msg)


if st.sidebar.button("Email me the fixes"):
    if len(st.session_state.messages) < 3:
        st.sidebar.warning("Upload a resume and get feedback first.")
    else:
        with st.spinner("Writing and sending your email..."):
            summary = ask_gemini(SUMMARY_REQUEST_PROMPT)
            try:
                send_email(st.session_state.email, summary)
                st.sidebar.success("Sent! Check your inbox.")
            except Exception as error:
                st.sidebar.error(f"Email failed: {error}")