# ResumeFix - AI Resume Reviewer

Upload your resume (PDF or image) and get 3 specific, ATS-friendly improvements
from Gemini. Email the fixes to yourself with one click.

## How it works
1. Enter your name and email
2. Upload your resume in the chat
3. Gemini returns an impression, exactly 3 fixes, and one strength
4. Click "Email me the fixes" to get a summary in your inbox

## Prompt design
- Scope: reviews resumes only, declines everything else
- Never invents experience; only rewords what the resume already says
- Refuses full rewrites, but offers its 3 fixes instead
- Judges ATS-friendliness (structure, keywords), never claims to predict a real ATS score

## Tech
Python, Streamlit, Google Gemini (google-genai), Gmail SMTP

## Run locally
```
pip install -r requirements.txt
```
Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in:
- GEMINI_API_KEY: from aistudio.google.com
- GMAIL_ADDRESS: your Gmail
- GMAIL_APP_PASSWORD: a Gmail App Password (needs 2-Step Verification)

```
streamlit run app.py
```