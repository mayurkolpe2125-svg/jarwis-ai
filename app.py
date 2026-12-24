import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from gtts import gTTS
import io, base64, json, os, urllib.parse, urllib.request, re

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

for k, v in [("history", []), ("last_reply", ""), ("last_audio", ""), ("stage_html", ""), ("auto_started", False), ("last_mode", "voice"), ("lang", "en"), ("last_msg_id", "")]:
    if k not in st.session_state:
        st.session_state[k] = v

S = chr(47)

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

def get_yt_id(query):
    try:
        q = urllib.parse.quote_plus(query or "lofi chill beats")
        url = "https:" + S + S + "https://youtube.com" + S + "results?search_query=" + q
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=5).read().decode("utf-8", errors="ignore")
        ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        return ids[0] if ids else "jfKfPfyJRdk"
    except Exception:
        return "jfKfPfyJRdk"

q = st.text_input("voice_bridge", key="voice_bridge_input")
if q and q.count("|") >= 3:
    mode, lang, msg_id, raw = q.split("|", 3)
    txt = raw.strip()
    if msg_id != st.session_state.last_msg_id:
        st.session_state.last_msg_id = msg_id
        st.session_state.last_mode = mode
        st.session_state.lang = lang
        st.session_state.auto_started = (mode == "voice")

        if mode == "clear":
            st.session_state.history = []
            st.session_state.last_audio = ""
            st.session_state.stage_html = ""
        elif txt:
            st.session_state.history.append({"sender": "MAYUR", "text": txt})
            sys_msg = (
                "You are Mayur's AI JARVIS. Reply ONLY in natural Marathi (मराठी देवनागरी लिपीत). Address him as 'सर' or 'मयूर'. Under 3 sentences. "
                "Also decide if user wants to open/play/search an app inside HUD: 'youtube', 'spotify', 'google', 'whatsapp', 'close', or 'none'. Return JSON with keys: reply, app, query."
                if lang == "mr" else
                "You are Mayur's AI JARVIS. Address him as Sir or Mayur. Be concise, witty, polite, and British. Under 3 sentences. "
                "Also decide if user wants to open/play/search an app inside HUD: 'youtube', 'spotify', 'google', 'whatsapp', 'close', or 'none'. Return JSON with keys: reply, app, query."
            )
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
                                "app": {"type": "STRING", "enum": ["none", "youtube", "spotify", "google", "whatsapp", "close"]},
                                "query": {"type": "STRING"}
                            },
                            "required": ["reply", "app", "query"]
                        }
                    )
                )
                data = json.loads(res.text)
                reply = data.get("reply", "Done, Sir.").strip()
                app_name = data.get("app", "none")
                app_query = data.get("query", "").strip()
                enc = urllib.parse.quote_plus(app_query)

                if app_name == "close":
                    st.session_state.stage_html = ""
                elif app_name == "youtube":
                    vid = get_yt_id(app_query)
                    yt_src = "https:" + S + S + "https://youtube.com" + S + "embed" + S + vid + "?autoplay=1"
                    st.session_state.stage_html = f'<iframe width="100%" height="190" src="{yt_src}" frameborder="0" allow="autoplay; encrypted-media" allowfullscreen style="border-radius:8px;"></iframe>'
                elif app_name == "spotify":
                    sp_src = "https:" + S + S + "https://spotify.com" + S + "embed" + S + "playlist" + S + "37i9dQZF1DX0XUfTFmNBRM?utm_source=generator&theme=0"
                    sp_link = "https:" + S + S + "https://spotify.com" + S + "search" + S + enc
                    st.session_state.stage_html = f'<iframe src="{sp_src}" width="100%" height="152" frameborder="0" allow="autoplay; clipboard-write; encrypted-media" style="border-radius:8px;"></iframe><div style="margin-top:4px;"><a href="{sp_link}" target="_blank" style="color:#1db954;font-size:12px;">Search "{app_query}" in Spotify ↗</a></div>'
                elif app_name == "google":
                    bg_src = "https:" + S + S + "https://bing.com" + S + "search?q=" + enc
                    st.session_state.stage_html = f'<iframe src="{bg_src}" width="100%" height="200" frameborder="0" style="border-radius:8px;background:#fff;"></iframe>'
                elif app_name == "whatsapp":
                    wa_link = "https:" + S + S + "wa.me" + S + "?text=" + enc
                    st.session_state.stage_html = f'<div style="padding:8px;color:#e0faff;">Message: "{app_query}" &nbsp; <a href="{wa_link}" target="_blank" style="background:#25d366;color:#030812;padding:6px 12px;border-radius:6px;text-decoration:none;font-weight:bold;">Send WhatsApp ↗</a></div>'
            except Exception as e:
                reply = f"Apologies Sir, error: {e}"

            st.session_state.history.append({"sender": "J.A.R.V.I.S.", "text": reply})
            st.session_state.last_reply = reply
            st.session_state.last_audio = make_audio_b64(reply, lang) if mode == "voice" else ""

hud_path = os.path.join(os.path.dirname(__file__), "hud.html")
with open(hud_path, "r", encoding="utf-8") as f:
    hud = f.read()

hud = (
    hud.replace("__HISTORY__", json.dumps(st.session_state.history))
       .replace("__LAST_AUDIO__", json.dumps(st.session_state.last_audio))
       .replace("__STAGE_HTML__", json.dumps(st.session_state.stage_html))
       .replace("__WAS_STARTED__", "true" if st.session_state.auto_started else "false")
       .replace("__LAST_MODE__", json.dumps(st.session_state.last_mode))
       .replace("__SAVED_LANG__", json.dumps(st.session_state.lang))
)
components.html(hud, height=740)
