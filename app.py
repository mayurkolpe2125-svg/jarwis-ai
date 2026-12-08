import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from gtts import gTTS
import io, base64, json

st.set_page_config(page_title="J.A.R.V.I.S. // MAYUR'S AI JARVIS", page_icon="🦾", layout="centered")

st.markdown("""<style>
.stApp { background-color: #030812; color: #00f0ff; }
h1 { color: #00f0ff !important; text-shadow: 0 0 15px #00f0ff; font-family: monospace; text-align: center; }
div[data-testid="stTextInput"] { opacity: 0; height: 0px; overflow: hidden; margin: 0; padding: 0; }
</style>""", unsafe_allow_html=True)

st.title("J.A.R.V.I.S. // AUTO-MODE")

api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
if not api_key:
    with st.sidebar:
        api_key = st.text_input("Paste Gemini API Key:", type="password").strip()
if not api_key:
    st.info("👈 Paste your Gemini API Key in the sidebar (or set GEMINI_API_KEY in Secrets), Sir.")
    st.stop()

for k, v in [("history", []), ("last_reply", ""), ("last_audio", ""), ("auto_started", False), ("last_mode", "voice"), ("lang", "en")]:
    if k not in st.session_state:
        st.session_state[k] = v

def make_audio_b64(text, lang):
    try:
        clean = text.replace("*", "").replace("#", "").replace("`", "")
        tts = gTTS(text=clean, lang="mr", slow=False) if lang == "mr" else gTTS(text=clean, lang="en", tld="co.uk", slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return base64.b64encode(fp.read()).decode("utf-8")
    except Exception:
        return ""

q = st.text_input("voice_bridge", key="voice_bridge_input")
if q and q.count("|") >= 2:
    mode, lang, raw = q.split("|", 2)
    txt = raw.strip()
    if txt:
        st.session_state.last_mode = mode
        st.session_state.lang = lang
        st.session_state.auto_started = (mode == "voice")
        if not st.session_state.history or st.session_state.history[-1]["text"] != txt:
            st.session_state.history.append({"sender": "MAYUR", "text": txt})
            sys_msg = (
                "You are Mayur's AI JARVIS. Reply ONLY in natural Marathi (मराठी देवनागरी लिपीत). Address him as 'सर' or 'मयूर'. Keep answers under 3 sentences."
                if lang == "mr" else
                "You are Mayur's AI JARVIS. Address him as Sir or Mayur. Be concise, witty, polite, and British. Under 3 sentences."
            )
            try:
                client = genai.Client(api_key=api_key)
                prompt = "\n".join([f"{m['sender']}: {m['text']}" for m in st.session_state.history[-8:]])
                res = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(system_instruction=sys_msg, temperature=0.7)
                )
                reply = res.text.strip()
            except Exception as e:
                reply = f"Apologies Sir, error: {e}"
            st.session_state.history.append({"sender": "J.A.R.V.I.S.", "text": reply})
            st.session_state.last_reply = reply
            st.session_state.last_audio = make_audio_b64(reply, lang) if mode == "voice" else ""

with open("hud.html", "r", encoding="utf-8") as f:
    hud = f.read()

hud = (
    hud.replace("__HISTORY__", json.dumps(st.session_state.history))
       .replace("__LAST_REPLY__", json.dumps(st.session_state.last_reply))
       .replace("__LAST_AUDIO__", json.dumps(st.session_state.last_audio))
       .replace("__WAS_STARTED__", "true" if st.session_state.auto_started else "false")
       .replace("__LAST_MODE__", json.dumps(st.session_state.last_mode))
       .replace("__SAVED_LANG__", json.dumps(st.session_state.lang))
)
components.html(hud, height=540)
