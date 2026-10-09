import smtplib
from email.mime.text import MIMEText

import streamlit as st
from google import genai
from google.genai import types

from prompts import SYSTEM_PROMPT, SUMMARY_REQUEST_PROMPT, WELCOME_MESSAGE_TEMPLATE

MODEL_NAME = "gemini-3.5-flash"
st.set_page_config(page_title="ResumeFix", page_icon="📄")

GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
GMAIL_ADDRESS = st.secrets["GMAIL_ADDRESS"]
GMAIL_APP_PASSWORD = st.secrets["GMAIL_APP_PASSWORD"]


@st.cache_resource
def get_gemini_client():
    return genai.Client(api_key=GEMINI_API_KEY)


gemini_client = get_gemini_client()

if "onboarded" not in st.session_state:
    st.title("📄 ResumeFix")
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