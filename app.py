import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from gtts import gTTS
import io, base64, json, os, urllib.parse, urllib.request, re

st.set_page_config(page_title="J.A.R.V.I.S. // ALL-IN-ONE HUD", page_icon="🦾", layout="centered")

st.markdown("""<style>
.stApp { background-color: #030812; color: #00f0ff; }
h1 { color: #00f0ff !important; text-shadow: 0 0 15px #00f0ff; font-family: monospace; text-align: center; }
div[data-testid="stTextInput"] { opacity: 0; height: 0px; overflow: hidden; margin: 0; padding: 0; }
</style>""", unsafe_allow_html=True)

st.title("J.A.R.V.I.S. // OMNI-HUD")

api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
if not api_key:
    with st.sidebar:
        api_key = st.text_input("Paste Gemini API Key:", type="password").strip()
if not api_key:
    st.info("👈 Paste your Gemini API Key in the sidebar (or set GEMINI_API_KEY in Secrets), Sir.")
    st.stop()

defaults = [
    ("history", []),
    ("last_audio", ""),
    ("widget", {"type": "none", "value": "", "extra": ""}),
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

def find_youtube_video_id(query):
    try:
        q = urllib.parse.quote_plus(query)
        req = urllib.request.Request(
            f"https://youtube.com{q}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        html = urllib.request.urlopen(req, timeout=5).read().decode("utf-8", errors="ignore")
        ids = re.findall(r"\"videoId\":\"([a-zA-Z0-9_-]{11})\"", html)
        return ids[0] if ids else ""
    except Exception:
        return ""

q = st.text_input("voice_bridge", key="voice_bridge_input")
if q and q.count("|") >= 4:
    mode, lang, wake_flag, msg_id, raw = q.split("|", 4)
    txt = raw.strip()
    if msg_id != st.session_state.last_msg_id:
        st.session_state.last_msg_id = msg_id
        st.session_state.lang = lang
        st.session_state.wake_mode = (wake_flag == "1")

        if mode == "clear":
            st.session_state.history = []
            st.session_state.last_audio = ""
            st.session_state.widget = {"type": "none", "value": "", "extra": ""}
        elif txt:
            st.session_state.last_mode = mode
            st.session_state.auto_started = (mode == "voice")
            st.session_state.history.append({"sender": "MAYUR", "text": txt})

            lang_rule = (
                "Reply ONLY in natural Marathi (मराठी देवनागरी लिपीत). Address him as 'सर' or 'मयूर'."
                if lang == "mr" else
                "Address him as Sir or Mayur. Be concise, witty, polite, and British."
            )
            sys_msg = (
                f"You are Mayur's AI JARVIS. {lang_rule} Keep 'reply' under 3 sentences. "
                "You control 4 built-in HUD apps: 'youtube', 'spotify', 'google', 'whatsapp', plus 'close' (if user says stop music/close player). "
                "Set 'app' to one of ['none','youtube','spotify','google','whatsapp','close'] and 'query' to the song/search/message text."
            )
            try:
                client = genai.Client(api_key=api_key)
                prompt = "\n".join([f"{m['sender']}: {m['text']}" for m in st.session_state.history[-8:]])
                res = client.models.generate_content(
                    model="gemini-3.5-flash -lite",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=sys_msg,
                        temperature=0.5,
                        response_mime_type="application/json",
                        response_schema={
                            "type": "OBJECT",
                            "properties": {
                                "reply": {"type": "STRING"},
                                "app": {"type": "STRING", "enum": ["none", "youtube", "spotify", "google", "whatsapp", "close"]},
                                "query": {"type": "STRING"}
                            },
                            "required": ["reply", "app", "query"]
                        }
                    )
                )
                data = json.loads(res.text)
                reply = data.get("reply", "Done, Sir.").strip()
                app_choice = data.get("app", "none")
                app_query = data.get("query", "").strip()

                if app_choice == "close":
                    st.session_state.widget = {"type": "none", "value": "", "extra": ""}
                elif app_choice == "youtube":
                    vid = find_youtube_video_id(app_query or "chill lofi beats")
                    st.session_state.widget = {"type": "youtube", "value": vid, "extra": app_query}
                elif app_choice == "spotify":
                    st.session_state.widget = {"type": "spotify", "value": urllib.parse.quote_plus(app_query), "extra": app_query}
                elif app_choice == "google":
                    st.session_state.widget = {"type": "google", "value": urllib.parse.quote_plus(app_query), "extra": app_query}
                elif app_choice == "whatsapp":
                    st.session_state.widget = {"type": "whatsapp", "value": urllib.parse.quote_plus(app_query), "extra": app_query}
            except Exception as e:
                reply = f"Apologies Sir, error: {e}"

            st.session_state.history.append({"sender": "J.A.R.V.I.S.", "text": reply})
            st.session_state.last_audio = make_audio_b64(reply, lang) if mode == "voice" else ""

hud_path = os.path.join(os.path.dirname(__file__), "hud.html")
with open(hud_path, "r", encoding="utf-8") as f:
    hud = f.read()

hud = (
    hud.replace("__HISTORY__", json.dumps(st.session_state.history))
       .replace("__LAST_AUDIO__", json.dumps(st.session_state.last_audio))
       .replace("__WIDGET__", json.dumps(st.session_state.widget))
       .replace("__WAS_STARTED__", "true" if st.session_state.auto_started else "false")
       .replace("__WAKE_MODE__", "true" if st.session_state.wake_mode else "false")
       .replace("__LAST_MODE__", json.dumps(st.session_state.last_mode))
       .replace("__SAVED_LANG__", json.dumps(st.session_state.lang))
)
components.html(hud, height=780)
