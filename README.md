# ResumeFix - AI Resume Reviewer

Upload your resume (PDF or image) and get 3 specific, ATS-friendly improvements
from Gemini. Email the fixes to yourself with one click.

## How it works
1. Enter your name and email
2. Upload your resume in the chat
3. Gemini returns an estimated fit score out of 100 for your target role, what's missing, and the top 3 actions
4. Click "Email me the fixes" to get a summary in your inbox

## Prompt design
- Scope: reviews resumes only, declines everything else
- Never invents experience; only rewords what the resume already says
- Refuses full rewrites, but offers its 3 fixes instead
- Judges ATS-friendliness (structure, keywords), never claims to predict a real ATS score
- Scores against a fixed 6-category rubric (skills 30, projects 25, format 15, impact 15, education 10, completeness 5), with temperature 0.2 for consistent resultsste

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