import html
import json
import re

import streamlit as st
from google import genai
from pypdf import PdfReader

MODELS = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-4-hydrogen"]

st.set_page_config(page_title="Resume Proof Check", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;800&display=swap');
@property --p {syntax:'<number>'; inherits:false; initial-value:0;}
.stApp {background:linear-gradient(125deg,#0d1028,#2b1259,#063b4a,#0d1028); background-size:300% 300%;
        animation:aurora 16s ease infinite; color:#eef2f8;}
header[data-testid="stHeader"] {background:transparent;}
h1 {font:800 3.4rem 'Bricolage Grotesque',sans-serif !important; color:#fff !important;}
.stApp label p, .stTabs button p {color:#eef2f8;}
.mark {background:linear-gradient(90deg,#22d3ee,#a78bfa,#f472b6,#22d3ee); background-size:300%;
       -webkit-background-clip:text; background-clip:text; color:transparent; animation:flow 5s linear infinite;}
[data-testid="stFileUploaderDropzone"], textarea, [data-testid="stAlert"] {
       background:rgba(255,255,255,.08) !important; color:#fff !important;
       border:1px solid rgba(255,255,255,.2) !important; backdrop-filter:blur(12px);}
.stButton button {width:100%; border:0; border-radius:40px; padding:.7rem;
       background:linear-gradient(90deg,#22d3ee,#a78bfa,#f472b6); background-size:200%;
       animation:flow 3s linear infinite; transition:transform .2s, box-shadow .2s;}
.stButton button:hover {transform:translateY(-3px); box-shadow:0 8px 30px #a78bfa88;}
.stButton button p {color:#0d1028; font-weight:800;}
.ring {width:200px; height:200px; border-radius:50%; margin:auto; display:grid; place-items:center;
       background:conic-gradient(var(--c) calc(var(--p)*1%), #ffffff18 0); --p:var(--s);
       animation:fill 1.6s ease-out, glow 2s ease-in-out infinite alternate;}
.ring b {width:160px; height:160px; border-radius:50%; background:#15153a; display:grid;
         place-items:center; font:800 48px 'Bricolage Grotesque',sans-serif;}
.row {border-left:4px solid; border-radius:12px; padding:12px 16px; margin:10px 0;
      background:rgba(255,255,255,.08); animation:rise .6s ease both; transition:transform .2s;}
.row:hover {transform:translateX(6px); background:rgba(255,255,255,.14);}
@keyframes aurora {0%,100%{background-position:0 50%} 50%{background-position:100% 50%}}
@keyframes flow {to{background-position:300% 0}}
@keyframes fill {from{--p:0}}
@keyframes glow {from{box-shadow:0 0 10px -4px var(--c)} to{box-shadow:0 0 45px -4px var(--c)}}
@keyframes rise {from{opacity:0; transform:translateY(16px)}}
@media (prefers-reduced-motion:reduce) {* {animation:none !important; transition:none !important;}}
</style>
""", unsafe_allow_html=True)


st.markdown("""
<style>
.stApp::before {content:""; position:fixed; inset:0; pointer-events:none;
  background-image:linear-gradient(#ffffff0d 1px,transparent 1px),linear-gradient(90deg,#ffffff0d 1px,transparent 1px);
  background-size:36px 36px;}
.fly {position:fixed; pointer-events:none; font-size:44px; opacity:.55; animation:bob 5s ease-in-out infinite;}
.bot {position:fixed; right:24px; bottom:16px; width:130px; pointer-events:none; animation:bob 3s ease-in-out infinite;}
.load {text-align:center; font-size:56px;}
.load span {display:inline-block; margin:0 8px; animation:bob .9s ease-in-out infinite;}
.load span:nth-child(2) {animation-delay:.2s} .load span:nth-child(3) {animation-delay:.4s}
@keyframes bob {50%{transform:translateY(-18px) rotate(8deg)}}
@media (max-width:900px) {.fly,.bot{display:none}}
</style>
<div class="fly" style="top:12%;right:8%">🎓</div>
<div class="fly" style="top:9%;right:28%;animation-delay:1s">📚</div>
<div class="fly" style="top:14%;left:52%;animation-delay:2s">💡</div>
<div class="fly" style="bottom:6%;left:45%;animation-delay:1.5s">✏️</div>
<div class="fly" style="bottom:22%;right:20%;animation-delay:.5s">🚀</div>
<div class="fly" style="bottom:4%;left:22%;animation-delay:2.5s">💻</div>
<svg class="bot" viewBox="0 0 120 130">
<path d="M60 8v18" stroke="#a78bfa" stroke-width="4"/><circle cx="60" cy="8" r="7" fill="#f472b6"/>
<rect x="22" y="26" width="76" height="58" rx="22" fill="#e8ecff"/>
<rect x="32" y="38" width="56" height="32" rx="14" fill="#15153a"/>
<circle cx="48" cy="52" r="6" fill="#22d3ee"/><circle cx="72" cy="52" r="6" fill="#22d3ee"/>
<path d="M50 62q10 7 20 0" stroke="#22d3ee" stroke-width="3" fill="none"/>
<path d="M12 90q24-10 48 6q24-16 48-6v30q-24-10-48 6q-24-16-48-6z" fill="#f472b6"/>
<path d="M60 96v30" stroke="#fff" stroke-width="3"/>
</svg>
""", unsafe_allow_html=True)

def squash(s):
    return re.sub(r"[^a-z0-9+#]", "", s.lower())


def row(title, note, color):
    st.markdown(f"<div class='row' style='border-color:{color}'><b>{html.escape(str(title))}</b>"
                f"<br>{html.escape(str(note))}</div>", unsafe_allow_html=True)


def analyze(resume, jd):
    prompt = (
        "Compare the resume with the job. Reply with ONLY JSON, keys: "
        "score (0-100), verdict (one sentence), "
        "matched (list of {skill, evidence}; evidence is an exact short quote from the resume), "
        "missing (list of {skill, how_to_learn}), "
        "questions (5 interview questions as strings), "
        "tips (3 honest resume improvements as strings).\n"
        f"RESUME:\n{resume}\nJOB:\n{jd}"
    )
    client = genai.Client()
    last = None
    for model in MODELS:
        try:
            out = client.interactions.create(model=model, input=prompt).output_text
            return json.loads(out[out.find("{"):out.rfind("}") + 1])
        except Exception as error:
            last = error
    raise last


st.markdown("<h1>Resume <span class='mark'>Proof Check</span></h1>", unsafe_allow_html=True)
st.write("Every matched skill is checked against the words in your resume.")

left, right = st.columns([1, 2], gap="large")
with left:
    pdf = st.file_uploader("Resume PDF", type="pdf")
    jd = st.text_area("Job description", height=220)
    clicked = st.button("Check my resume")

with right:
    if clicked:
        st.session_state.pop("result", None)
        if not (pdf and jd.strip()):
            st.warning("Upload a resume and paste a job description.")
        else:
            text = "\n".join(p.extract_text() or "" for p in PdfReader(pdf).pages)
            text = re.sub(r"\S+@\S+|\d{10}", "[hidden]", text)
            try:
                loader = st.empty()
                loader.markdown("<div class='load'><span>📖</span><span>🤖</span><span>🔍</span>"
                                "<p style='font-size:18px'>Reading your resume...</p></div>",
                                unsafe_allow_html=True)
                st.session_state.result = (analyze(text, jd), text)
                loader.empty()
            except Exception as error:
                loader.empty()
                st.error(f"AI did not answer. Try again in a few minutes. {str(error)[:150]}")

    if "result" not in st.session_state:
        st.info("Your result will appear here.")
    else:
        data, text = st.session_state.result
        score = max(0, min(100, int(data.get("score", 0))))
        color = "#5fd39a" if score >= 70 else "#ffe45c" if score >= 40 else "#ff7a6b"
        st.markdown(f"<div class='ring' style='--s:{score};--c:{color}'><b>{score}%</b></div>",
                    unsafe_allow_html=True)
        if score >= 70:
            st.balloons()
        st.write(data.get("verdict", ""))

        matched = data.get("matched", [])
        source = squash(text)
        proof = [bool(squash(m.get("evidence", ""))) and squash(m.get("evidence", "")) in source
                 for m in matched]
        st.write(f"Proof found for {sum(proof)} of {len(matched)} matched skills.")

        t1, t2, t3, t4 = st.tabs(["Proof", "Skills to learn", "Interview practice", "Resume tips"])
        with t1:
            for m, ok in zip(matched, proof):
                note = f"“{m.get('evidence', '')}”" if ok else "Quote not found. Verify this yourself."
                row(m.get("skill", ""), note, "#5fd39a" if ok else "#ff7a6b")
        with t2:
            for m in data.get("missing", []):
                row(m.get("skill", ""), m.get("how_to_learn", ""), "#ffe45c")
        with t3:
            for q in data.get("questions", []):
                row(q, "", "#7fb2ff")
        with t4:
            for tip in data.get("tips", []):
                row(tip, "", "#7fb2ff")
        st.download_button("Download report", json.dumps(data, indent=2), "report.json")
