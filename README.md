# AI Resume Proof Check

Compares a resume with a job description using Python, Streamlit and the Gemini API, then checks the AI's evidence against the resume text.

## Features
- Match score with a short verdict
- Proof check: each quoted evidence is verified in Python
- Skills to learn, interview questions and resume tips
- Hides email addresses and 10-digit phone numbers before sending text to the AI
- Tries another model if one fails
- Downloadable report

## Run locally (Windows PowerShell)
```
pip install -r requirements.txt
$env:GEMINI_API_KEY="your_key"
streamlit run web.py
```

## Limitations
The score is an AI estimate, not a company ATS score.
