import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from gtts import gTTS
import io, base64, json, os, urllib.parse

st.set_page_config(page_title="J.A.R.V.I.S. // MAYUR'S AI", page_icon="🦾", layout="centered")

st.markdown("""<style>
.stApp { background-color: #030812; color: #00f0ff; }
h1 { color: #00f0ff !important; text-shadow: 0 0 15px #00f0ff; font-family: monospace; text-align: center; }
div[data-testid="stTextInput"] { opacity: 0; height: 0px; overflow: hidden; margin: 0; padding: 0; }
</style>""", unsafe_allow_html=True)

st.title("J.A.R.V.I.S. // MARK III")

api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
if not api_key:
    with st.sidebar:
        api_key = st.text_input("Paste Gemini API Key:", type="password").strip()
if not api_key:
    st.info("👈 Paste your Gemini API Key in the sidebar (or set GEMINI_API_KEY in Secrets), Sir.")
    st.stop()

defaults = [
    ("history", []),
    ("last_reply", ""),
    ("last_audio", ""),
    ("launch_url", ""),
    ("auto_started", False),
    ("wake_mode", False),
    ("last_mode", "voice"),
    ("lang", "en"),
    ("last_msg_id", "")
]
for k, v in defaults:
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

def build_app_url(app_name, query):
    q = urllib.parse.quote_plus(query.strip()) if query else ""
    app = app_name.lower().strip()
    if app == "youtube":
        return f"https://youtube.com{q}" if q else "https://youtube.com"
    elif app == "whatsapp":
        return f"https://whatsapp.com{q}" if q else "https://whatsapp.com"
    elif app == "spotify":
        return f"https://spotify.com{q}" if q else "https://spotify.com"
    elif app == "google":
        return f"https://google.com{q}" if q else "https://google.com"
    return ""

q = st.text_input("voice_bridge", key="voice_bridge_input")
if q and q.count("|") >= 4:
    mode, lang, wake_flag, msg_id, raw = q.split("|", 4)
    txt = raw.strip()
    if msg_id != st.session_state.last_msg_id:
        st.session_state.last_msg_id = msg_id
        st.session_state.lang = lang
        st.session_state.wake_mode = (wake_flag == "1")
        st.session_state.launch_url = ""

        if mode == "clear":
            st.session_state.history = []
            st.session_state.last_reply = ""
            st.session_state.last_audio = ""
        elif txt:
            st.session_state.last_mode = mode
            st.session_state.auto_started = (mode == "voice")
            st.session_state.history.append({"sender": "MAYUR", "text": txt})

            lang_rule = (
                "Reply ONLY in natural Marathi (मराठी देवनागरी लिपीत). Address him as 'सर' or 'मयूर'."
                if lang == "mr" else
                "Address him as Sir or Mayur. Be concise, witty, polite, and British."
            )
            sys_msg = f"""You are Mayur's AI JARVIS. {lang_rule} Keep 'reply' under 3 sentences.
You can control 4 apps: 'youtube', 'whatsapp', 'spotify', 'google'.
If the user asks to open, search, play, or message using one of these 4 apps, set 'app' to that app name and 'query' to the search/message text (or empty string if just opening). Otherwise set 'app' to 'none' and 'query' to ''."""

            try:
                client = genai.Client(api_key=api_key)
                prompt = "\n".join([f"{m['sender']}: {m['text']}" for m in st.session_state.history[-8:]])
                res = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=sys_msg,
                        temperature=0.5,
                        response_mime_type="application/json",
                        response_schema={
                            "type": "OBJECT",
                            "properties": {
                                "reply": {"type": "STRING"},
                                "app": {"type": "STRING", "enum": ["none", "youtube", "whatsapp", "spotify", "google"]},
                                "query": {"type": "STRING"}
                            },
                            "required": ["reply", "app", "query"]
                        }
                    )
                )
                data = json.loads(res.text)
                reply = data.get("reply", "Done, Sir.").strip()
                target_app = data.get("app", "none")
                target_query = data.get("query", "")
                if target_app != "none":
                    st.session_state.launch_url = build_app_url(target_app, target_query)
            except Exception as e:
                reply = f"Apologies Sir, system error: {e}"

            st.session_state.history.append({"sender": "J.A.R.V.I.S.", "text": reply})
            st.session_state.last_reply = reply
            st.session_state.last_audio = make_audio_b64(reply, lang) if mode == "voice" else ""

hud_path = os.path.join(os.path.dirname(__file__), "hud.html")
with open(hud_path, "r", encoding="utf-8") as f:
    hud = f.read()

hud = (
    hud.replace("__HISTORY__", json.dumps(st.session_state.history))
       .replace("__LAST_AUDIO__", json.dumps(st.session_state.last_audio))
       .replace("__LAUNCH_URL__", json.dumps(st.session_state.launch_url))
       .replace("__WAS_STARTED__", "true" if st.session_state.auto_started else "false")
       .replace("__WAKE_MODE__", "true" if st.session_state.wake_mode else "false")
       .replace("__LAST_MODE__", json.dumps(st.session_state.last_mode))
       .replace("__SAVED_LANG__", json.dumps(st.session_state.lang))
)
components.html(hud, height=620)

