import streamlit as st
from google import genai
from google.genai import types
from gtts import gTTS
import io, json, urllib.parse

st.set_page_config(page_title="J.A.R.V.I.S. // MAYUR'S AI", page_icon="🦾", layout="centered")

st.markdown("<style>.stApp{background-color:#030812;color:#00f0ff;}h1{color:#00f0ff!important;text-align:center;font-family:monospace;}</style>", unsafe_allow_html=True)
st.title("J.A.R.V.I.S. // MARK IV")

api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
if not api_key:
    with st.sidebar:
        api_key = st.text_input("Paste Gemini API Key:", type="password").strip()
if not api_key:
    st.info("👈 Paste your Gemini API Key in the sidebar (or set GEMINI_API_KEY in Secrets), Sir.")
    st.stop()

if "history" not in st.session_state:
    st.session_state.history = []
if "launch_url" not in st.session_state:
    st.session_state.launch_url = ""
if "launch_label" not in st.session_state:
    st.session_state.launch_label = ""
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None

# Top Control Bar
c1, c2, c3 = st.columns([2, 2, 1])
with c1:
    lang = st.selectbox("Language", ["English", "मराठी (Marathi)"], label_visibility="collapsed")
with c2:
    voice_on = st.toggle("🔊 Voice Reply", value=True)
with c3:
    if st.button("🗑️ Clear", use_container_width=True):
        st.session_state.history = []
        st.session_state.launch_url = ""
        st.session_state.last_audio = None
        st.rerun()

# Quick App Control Deck (4 Apps)
b1, b2, b3, b4 = st.columns(4)
b1.link_button("▶ YouTube", "https://youtube.com", use_container_width=True)
b2.link_button("💬 WhatsApp", "https://whatsapp.com", use_container_width=True)
b3.link_button("🎵 Spotify", "https://spotify.com", use_container_width=True)
b4.link_button("🔍 Google", "https://google.com", use_container_width=True)

def build_app_url(app_name, query):
    q = urllib.parse.quote_plus(query.strip()) if query else ""
    a = app_name.lower().strip()
    if a == "youtube":
        return (f"https://youtube.com{q}" if q else "https://youtube.com"), f"▶ Open YouTube ({query})" if query else "▶ Open YouTube"
    if a == "whatsapp":
        return (f"https://whatsapp.com{q}" if q else "https://whatsapp.com"), f"💬 Open WhatsApp ({query})" if query else "💬 Open WhatsApp"
    if a == "spotify":
        return (f"https://spotify.com{q}" if q else "https://spotify.com"), f"🎵 Open Spotify ({query})" if query else "🎵 Open Spotify"
    if a == "google":
        return (f"https://google.com{q}" if q else "https://google.com"), f"🔍 Search Google ({query})" if query else "🔍 Open Google"
    return "", ""

def make_audio(text, is_mr):
    try:
        clean = text.replace("*", "").replace("#", "").replace("`", "")
        tts = gTTS(text=clean, lang="mr", slow=False) if is_mr else gTTS(text=clean, lang="en", tld="co.uk", slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None

# Render Chat History
for msg in st.session_state.history:
    role = "user" if msg["sender"] == "MAYUR" else "assistant"
    avatar = "🧑‍💻" if role == "user" else "🦾"
    with st.chat_message(role, avatar=avatar):
        st.write(msg["text"])

# Show Active App Launch Button & Audio Player
if st.session_state.launch_url:
    st.link_button(f"🚀 {st.session_state.launch_label}", st.session_state.launch_url, type="primary", use_container_width=True)

if st.session_state.last_audio:
    st.audio(st.session_state.last_audio, format="audio/mp3", autoplay=True)

# Voice Input (Native Streamlit Mic) + Text Input
audio_prompt = st.audio_input("🎙️ Speak command to JARVIS")
text_prompt = st.chat_input("Ask JARVIS or say 'Play Arijit Singh on YouTube'...")

user_input = None
is_marathi = lang.startswith("मराठी")

if text_prompt:
    user_input = text_prompt
elif audio_prompt:
    audio_bytes = audio_prompt.read()
    if audio_bytes and audio_bytes != st.session_state.get("prev_audio_bytes"):
        st.session_state.prev_audio_bytes = audio_bytes
        try:
            client = genai.Client(api_key=api_key)
            transcribe_res = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[
                    "Transcribe this audio accurately in English or Marathi. Return ONLY the spoken words, nothing else.",
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
                ]
            )
            user_input = transcribe_res.text.strip()
        except Exception as e:
            st.error(f"Audio transcription error: {e}")

if user_input:
    st.session_state.history.append({"sender": "MAYUR", "text": user_input})
    st.session_state.launch_url = ""
    st.session_state.last_audio = None

    lang_rule = (
        "Reply ONLY in natural Marathi (मराठी देवनागरी लिपीत). Address him as 'सर' or 'मयूर'."
        if is_marathi else
        "Address him as Sir or Mayur. Be concise, witty, polite, and British."
    )
    sys_msg = (
        f"You are Mayur's AI JARVIS. {lang_rule} Keep 'reply' under 3 sentences. "
        "You control 4 apps: 'youtube', 'whatsapp', 'spotify', 'google'. "
        "If the user asks to open, search, play, or message using one of these 4 apps, set 'app' to that app name and 'query' to the search/message text (or empty string if just opening). Otherwise set 'app' to 'none' and 'query' to ''."
    )

    try:
        client = genai.Client(api_key=api_key)
        prompt = "\n".join([f"{m['sender']}: {m['text']}" for m in st.session_state.history[-8:]])
        res = client.models.generate_content(
            model="gemini-2.5-flash",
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
            url, label = build_app_url(target_app, target_query)
            st.session_state.launch_url = url
            st.session_state.launch_label = label
    except Exception as e:
        reply = f"Apologies Sir, system error: {e}"

    st.session_state.history.append({"sender": "J.A.R.V.I.S.", "text": reply})
    if voice_on:
        st.session_state.last_audio = make_audio(reply, is_marathi)
    st.rerun()
