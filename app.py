import smtplib
from email.mime.text import MIMEText
import smtplib
import time
from email.mime.text import MIMEText
import streamlit as st
from google import genai
from google.genai import types

from prompts import SYSTEM_PROMPT, SUMMARY_REQUEST_PROMPT, WELCOME_MESSAGE_TEMPLATE

MODEL_NAME = "gemini-2.5-flash"
st.set_page_config(page_title="ResumeFix")

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&display=swap');
:root { --bg:#111315; --card:#181B1E; --line:#2A2E33; --ink:#ECE8E1; --muted:#8E949B; --accent:#C9A66B; }

.stApp { background: var(--bg); }
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeaderActionElements"] { display: none; }
.block-container { max-width: 760px; padding-top: 3.5rem; padding-bottom: 6rem; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent; }

.stApp, p, label, input, textarea, .stButton button { font-family: 'Inter', sans-serif; }
h1 { font-family: 'Fraunces', serif; font-weight: 600; font-size: 2.6rem; letter-spacing: -0.01em; color: var(--ink); }
.eyebrow { font-family: 'Inter', sans-serif; font-size: .72rem; font-weight: 600; letter-spacing: .18em; text-transform: uppercase; color: var(--accent); margin-bottom: .4rem; }
[data-testid="stCaptionContainer"] { color: var(--muted); }

[data-testid="stForm"] { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 1.5rem; }
[data-baseweb="input"], [data-baseweb="textarea"] { background: #14171A; border: 1px solid var(--line); border-radius: 8px; }
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea { background: transparent; }
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within { border-color: var(--accent); }

.stButton > button, [data-testid="stFormSubmitButton"] > button {
    background: var(--accent); border: none; border-radius: 8px;
    padding: .55rem 1.4rem; font-weight: 600; transition: background .15s;
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p { color: #111315; }
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover { background: #D8B87F; }
[data-testid="stSidebar"] .stButton > button { background: transparent; border: 1px solid var(--accent); }
[data-testid="stSidebar"] .stButton > button p { color: var(--accent); }
[data-testid="stSidebar"] .stButton > button:hover { background: rgba(201,166,107,.12); }

[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] { display: none; }
[data-testid="stChatMessage"] { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 1rem 1.25rem; margin-bottom: .75rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background: #1E2226; }
.role-label { font-size: .68rem; font-weight: 600; letter-spacing: .16em; color: var(--muted); margin-bottom: .35rem; }
[data-testid="stChatInput"] { border-radius: 10px; }
[data-testid="stSidebar"] { background: #0D0F10; border-right: 1px solid var(--line); }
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
    st.html('<div class="eyebrow">Resume review</div>')
    st.title("ResumeFix")
    st.caption("Get a role-specific score, see what's missing, and email yourself the results.")

    with st.form("onboarding_form"):
        name = st.text_input("Your name")
        email = st.text_input("Your email address", placeholder="you@example.com")
        submitted = st.form_submit_button("Continue")

    if submitted:
        if not name.strip() or "@" not in email:
            st.warning("Please enter your name and a valid email.")
        else:
            st.session_state.name = name.strip()
            st.session_state.email = email.strip()
            st.session_state.chat = gemini_client.chats.create(
                model=MODEL_NAME,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.2,
                ),
            )
            st.session_state.messages = []
            st.session_state.onboarded = True
            st.rerun()
    st.stop()


def render_message(message):
    label = "YOU" if message["role"] == "user" else "RESUMEFIX"
    with st.chat_message(message["role"]):
        st.html(f'<div class="role-label">{label}</div>')
        st.write(message["content"])


def add_message(role, content):
    st.session_state.messages.append({"role": role, "content": content})
    render_message(st.session_state.messages[-1])


def ask_gemini(parts):
    for attempt in range(4):
        try:
            return st.session_state.chat.send_message(parts).text
        except Exception as error:
            msg = str(error)
            busy = any(c in msg for c in ("429", "503", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
            if busy and attempt < 3:
                time.sleep(3 * (attempt + 1))
                continue
            if busy:
                return "The AI service is busy right now. Please wait a minute and try again."
            return f"Sorry, something went wrong: {error}"


def build_context():
    role = st.session_state.target_role.strip()
    jd = st.session_state.job_desc.strip()
    if not role:
        return "Target role: not provided. Give a general ATS-readiness score."
    text = f"Target role: {role}."
    if jd:
        text += f"\n\nJob description:\n{jd[:4000]}"
    return text


# Sidebar fields must run BEFORE the chat code that reads them,
# because Streamlit executes the script top to bottom.
st.sidebar.markdown("### ResumeFix")
st.sidebar.caption("Role-specific resume review")
st.sidebar.divider()
st.sidebar.text_input("Target role", key="target_role", placeholder="e.g. Cyber Security Analyst")
st.sidebar.text_area("Job description (optional)", key="job_desc", height=120)
st.sidebar.divider()

st.title("ResumeFix")
st.caption(f"Signed in as {st.session_state.name} - fixes go to {st.session_state.email}")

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
        role = st.session_state.target_role.strip()
        parts.append(types.Part.from_bytes(data=resume.getvalue(), mime_type=resume.type))
        parts.append(build_context())
        label = f"Uploaded: {resume.name}"
        if role:
            label += f" (target role: {role})"
        add_message("user", label)
        if not user_input.text:
            parts.append("Please review and score this resume.")
    if user_input.text:
        parts.append(user_input.text)
        add_message("user", user_input.text)

    with st.spinner("Reviewing your resume..."):
        answer = ask_gemini(parts)
    add_message("assistant", answer)


def send_email(to_address, body):
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "Your ResumeFix feedback"
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = to_address
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.starttls()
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