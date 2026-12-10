# ======================================================================
# NEXA AI - final single file
# Install once:  pip install streamlit groq pypdf python-docx python-pptx Authlib httpx
# Run:           streamlit run app.py
# Secrets file:  .streamlit/secrets.toml  ->  GROQ_API_KEY = "your key"
# Optional: [auth] section for Google login,
#           TWILIO_SID / TWILIO_TOKEN / TWILIO_FROM for real SMS OTP
# ======================================================================

import streamlit as st
import os
from groq import Groq
import html  # ADDED
import uuid  # ADDED
import json, hashlib, secrets, time, base64, io  # ADDED


# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Nexa AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================
# CUSTOM COLOURS AND DESIGN (ADDED)
# Pure CSS only. Remove this whole block
# and the app goes back to the old look.
# =====================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600;700;800&family=Inter:wght@400;500;600&display=swap');

/* ---------- Page background: soft colour glow ---------- */
.stApp {
    background-image:
        radial-gradient(circle at 8% 5%,  rgba(124,58,237,0.22), transparent 38%),
        radial-gradient(circle at 95% 15%, rgba(236,72,153,0.16), transparent 35%),
        radial-gradient(circle at 80% 95%, rgba(6,182,212,0.18), transparent 40%);
    background-attachment: fixed;
}

/* ---------- Fonts (headings + text only, icons untouched) ---------- */
h1, h2, h3 {
    font-family: 'Poppins', sans-serif !important;
}
.stMarkdown p, .stMarkdown li,
[data-testid="stCaptionContainer"], textarea {
    font-family: 'Inter', sans-serif !important;
}

/* ---------- Main title: moving gradient ---------- */
h1 {
    background: linear-gradient(90deg, #7C3AED, #EC4899, #F59E0B, #7C3AED);
    background-size: 200% auto;
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800 !important;
    animation: nx-shift 8s linear infinite;
}
@keyframes nx-shift {
    to { background-position: 200% center; }
}

/* ---------- Sub headings ---------- */
h2, h3 {
    background: linear-gradient(90deg, #7C3AED, #EC4899);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

/* ---------- Captions ---------- */
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: #8B5CF6;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background-image: linear-gradient(180deg,
        rgba(124,58,237,0.28),
        rgba(236,72,153,0.16) 55%,
        rgba(6,182,212,0.20));
    border-right: 1px solid rgba(124,58,237,0.45);
    box-shadow: 4px 0 24px rgba(124,58,237,0.15);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    padding: 6px 12px;
    margin: 2px 0;
    border-radius: 10px;
    transition: background 0.2s ease, transform 0.2s ease;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p:hover {
    background: rgba(124,58,237,0.18);
    transform: translateX(4px);
}

/* ---------- Buttons ---------- */
.stButton > button {
    background: linear-gradient(90deg, #7C3AED, #EC4899);
    color: #ffffff;
    border: none;
    border-radius: 12px;
    font-weight: 600;
    padding: 0.55rem 1rem;
    box-shadow: 0 4px 14px rgba(124,58,237,0.35);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.stButton > button p {
    color: #ffffff;
}
.stButton > button:hover {
    border: none;
    color: #ffffff;
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(236,72,153,0.45);
}
.stButton > button:active {
    transform: translateY(0) scale(0.98);
}

/* ---------- Chat bubbles: AI = cyan, You = violet ---------- */
[data-testid="stChatMessage"] {
    border-radius: 18px;
    padding: 14px 16px;
    margin-bottom: 12px;
    background: rgba(6,182,212,0.10);
    border: 1px solid rgba(6,182,212,0.30);
    border-left: 5px solid #06B6D4;
    box-shadow: 0 2px 12px rgba(6,182,212,0.10);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: rgba(124,58,237,0.12);
    border: 1px solid rgba(124,58,237,0.32);
    border-left: 5px solid #7C3AED;
    box-shadow: 0 2px 12px rgba(124,58,237,0.12);
}

/* ---------- Chat avatars ---------- */
[data-testid="stChatMessageAvatarUser"],
[data-testid="chatAvatarIcon-user"] {
    background: linear-gradient(135deg, #7C3AED, #EC4899) !important;
}
[data-testid="stChatMessageAvatarAssistant"],
[data-testid="chatAvatarIcon-assistant"] {
    background: linear-gradient(135deg, #06B6D4, #7C3AED) !important;
}

/* ---------- Chat input ---------- */
[data-testid="stChatInput"] {
    border: 2px solid rgba(124,58,237,0.70);
    border-radius: 18px;
    box-shadow: 0 0 18px rgba(124,58,237,0.30);
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
}
[data-testid="stChatInput"]:focus-within {
    border-color: #EC4899;
    box-shadow: 0 0 22px rgba(236,72,153,0.45);
}
[data-testid="stBottom"] > div {
    background: transparent;
}

/* ---------- Alerts (success / error) ---------- */
[data-testid="stAlert"] {
    border-radius: 14px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.08);
}

/* ---------- Divider: rainbow line ---------- */
hr {
    border: none !important;
    height: 3px !important;
    background: linear-gradient(90deg, #7C3AED, #EC4899, #F59E0B) !important;
    border-radius: 3px;
    opacity: 0.85;
}

/* ---------- Scrollbar ---------- */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, #7C3AED, #EC4899);
    border-radius: 8px;
}

/* ---------- Respect "reduce motion" setting ---------- */
@media (prefers-reduced-motion: reduce) {
    h1 { animation: none; }
    .stButton > button,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stChatInput"] { transition: none; }
}
</style>
""", unsafe_allow_html=True)



# =====================================
# AI CONFIGURATION
# =====================================

MODEL_NAME = "openai/gpt-oss-120b"

SYSTEM_PROMPT = """
You are Nexa AI, a friendly, intelligent and helpful AI assistant.

Your responsibilities:
- Answer questions clearly and accurately.
- Help users learn Python, Java and other programming languages.
- Explain difficult topics in simple language.
- Help with coding, debugging and problem solving.
- Be polite, friendly and conversational.
- Remember the conversation context when answering follow-up questions.
"""


# =====================================
# GET API KEY
# =====================================

def get_api_key():

    try:
        api_key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        api_key = ""

    return api_key or os.environ.get("GROQ_API_KEY", "")


# =====================================
# AI RESPONSE FUNCTION
# =====================================

def get_ai_response(messages):

    api_key = get_api_key()

    if not api_key:
        raise ValueError(
            "Groq API key is missing. "
            "Please add GROQ_API_KEY to .streamlit/secrets.toml"
        )

    client = Groq(api_key=api_key)

    conversation = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # KEEP RECENT CONVERSATION CONTEXT

    conversation.extend(messages[-20:])

    completion = client.chat.completions.create(
        model=MODEL_NAME,
        messages=conversation,
        temperature=st.session_state.get("nx_temp", 0.7),  # CHANGED (settings)
        max_completion_tokens=st.session_state.get("nx_max", 1024)  # CHANGED (settings)
    )

    return completion.choices[0].message.content


# =====================================
# INITIALIZE SESSION STATE
# =====================================

if "chat_started" not in st.session_state:
    st.session_state.chat_started = False

if "messages" not in st.session_state:
    st.session_state.messages = []


# =====================================
# NEW FEATURES (ADDED)
# Login (mobile OTP / Google / guest), saved chats with search,
# pin / rename / download / archive / delete, working settings,
# voice input, file reading (image, PDF, Word, PPT, text),
# suggestion buttons and an editable profile.
# =====================================

NX_MODELS = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
NX_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
NX_STT_MODEL = "whisper-large-v3-turbo"
NX_STYLES = {
    "Balanced": "",
    "Short": "\nKeep every answer short and to the point.",
    "Detailed": "\nGive detailed, step-by-step answers with examples.",
    "Teacher": "\nExplain like a patient teacher for a complete beginner, with simple examples.",
}
NX_AVATARS = ["Initials", "😀", "😎", "🤖", "🦊", "🐱", "🚀", "🎓"]
NX_SUGGESTIONS = [
    "🐍 Explain Python decorators",
    "☕ Java vs Python: which to learn?",
    "🐞 Help me debug my code",
    "💡 Quiz me on loops",
]
NX_DIR = "nexa_data"

NX_CSS = """<style>
.stDownloadButton > button {
    background: linear-gradient(90deg, #7C3AED, #EC4899); color: #fff;
    border: none; border-radius: 12px; font-weight: 600;
    box-shadow: 0 4px 14px rgba(124,58,237,0.35);
}
.stDownloadButton > button p { color: #fff; }
button:disabled { opacity: 0.5; }
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] .stButton > button {
    background: rgba(124,58,237,0.10); color: inherit; box-shadow: none;
    justify-content: flex-start; text-align: left; font-weight: 500;
    padding: 0.35rem 0.7rem;
}
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] .stButton > button p { color: inherit; }
[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] .stButton > button:hover {
    background: rgba(124,58,237,0.25); transform: none; box-shadow: none; color: inherit;
}
.nx-profile { display: flex; gap: 10px; align-items: center; padding: 10px;
    border-radius: 14px; background: rgba(124,58,237,0.12);
    border: 1px solid rgba(124,58,237,0.30); margin: 6px 0; }
.nx-av { width: 38px; height: 38px; border-radius: 50%; color: #fff; font-weight: 700;
    background: linear-gradient(135deg, #7C3AED, #EC4899); font-size: 1.1rem;
    display: flex; align-items: center; justify-content: center; }
.nx-profile span { font-size: 0.75rem; opacity: 0.7; }
</style>"""


# ---------- storage (JSON files, one per user) ----------

def _nx_read(name, default):
    # CLOUD BACKEND (Firebase Firestore) - added, original code kept below.
    try:
        import firebase_backend as _nx_fb
        return _nx_fb.read_json(name, default)
    except Exception:
        pass
    try:
        with open(os.path.join(NX_DIR, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _nx_write(name, obj):
    # Original local save first (kept exactly as before - local backup).
    try:
        os.makedirs(NX_DIR, exist_ok=True)
        with open(os.path.join(NX_DIR, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
    except Exception:
        pass
    # CLOUD BACKEND (Firebase Firestore) - added sync, never raises.
    try:
        import firebase_backend as _nx_fb
        _nx_fb.write_json(name, obj)
    except Exception:
        pass


def _nx_state():
    ss = st.session_state
    ss.setdefault("nx_chats", [])
    ss.setdefault("nx_active", None)
    ss.setdefault("nx_user", "Guest")
    ss.setdefault("nx_avatar", "Initials")
    ss.setdefault("nx_file_ver", 0)
    ss.setdefault("nx_mic_ver", 0)
    ss.setdefault("nx_model", MODEL_NAME if MODEL_NAME in NX_MODELS else NX_MODELS[0])
    ss.setdefault("nx_temp", 0.7)
    ss.setdefault("nx_max", 1024)
    ss.setdefault("nx_style", "Balanced")
    return ss


def _nx_uid():
    return (st.session_state.get("nx_auth") or {}).get("uid")


def _nx_persist():
    uid = _nx_uid()
    if uid:
        _nx_write(f"chats_{uid}.json", st.session_state.nx_chats)


# ---------- login ----------

def _nx_start(auth):
    ss = _nx_state()
    ss.nx_auth = auth
    ss.nx_user = auth["name"]
    if auth.get("uid"):
        profile = _nx_read("users.json", {}).get(auth["uid"], {})
        ss.nx_user = profile.get("name", auth["name"])
        ss.nx_avatar = profile.get("avatar", "Initials")
        ss.nx_chats = _nx_read(f"chats_{auth['uid']}.json", [])


def _nx_google_user():
    u = getattr(st, "user", None)
    if u is not None and getattr(u, "is_logged_in", False):
        email = getattr(u, "email", "") or "user"
        name = getattr(u, "name", None) or email.split("@")[0]
        return {"uid": "g_" + hashlib.sha1(email.encode()).hexdigest()[:12],
                "name": name, "method": "google", "contact": email}
    return None


def _nx_send_sms(to, code):
    """Sends a real SMS only if TWILIO_SID / TWILIO_TOKEN / TWILIO_FROM are in secrets."""
    try:
        sid = st.secrets.get("TWILIO_SID", "")
        tok = st.secrets.get("TWILIO_TOKEN", "")
        frm = st.secrets.get("TWILIO_FROM", "")
        if not (sid and tok and frm):
            return False
        import httpx
        r = httpx.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                       auth=(sid, tok), timeout=15,
                       data={"To": to, "From": frm, "Body": f"Your Nexa AI code is {code}"})
        return r.status_code < 300
    except Exception:
        return False


def _nx_send_otp():
    ss = st.session_state
    digits = "".join(ch for ch in ss.get("nx_su_phone", "") if ch.isdigit())
    if not 10 <= len(digits) <= 15:
        ss.nx_login_msg = "Please enter a valid mobile number with country code."
        return
    code = f"{secrets.randbelow(10**6):06d}"
    ss.nx_otp = {"digits": digits, "code": code, "exp": time.time() + 300,
                 "name": ss.get("nx_su_name", "").strip() or "User",
                 "sms": _nx_send_sms("+" + digits, code)}
    ss.nx_login_msg = ""


def _nx_verify_otp():
    ss = st.session_state
    otp = ss.get("nx_otp")
    if not otp or time.time() > otp["exp"]:
        ss.nx_login_msg = "Code expired. Please send a new one."
    elif ss.get("nx_su_code", "").strip() != otp["code"]:
        ss.nx_login_msg = "Wrong code. Please try again."
    else:
        _nx_start({"uid": "p_" + otp["digits"], "name": otp["name"],
                   "method": "phone", "contact": "+" + otp["digits"]})
        users = _nx_read("users.json", {})
        users.setdefault("p_" + otp["digits"], {"name": otp["name"], "avatar": "Initials"})
        _nx_write("users.json", users)
        _nx_start(ss.nx_auth)
        ss.pop("nx_otp", None)
        ss.nx_login_msg = ""


def _nx_logout():
    ss = st.session_state
    method = (ss.get("nx_auth") or {}).get("method")
    for k in [k for k in ss.keys() if k.startswith("nx_")]:
        del ss[k]
    ss.messages = []
    ss.chat_started = False
    if method == "google":
        st.logout()


def nx_login_gate():
    """Shows the login page until the person signs in (or continues as guest)."""
    ss = _nx_state()
    if ss.get("nx_auth"):
        return
    google = _nx_google_user()
    if google:
        _nx_start(google)
        return

    st.title("🤖 Nexa AI")
    st.caption("Sign in to save your chats, or continue as a guest.")
    tab_phone, tab_google, tab_guest = st.tabs(["📱 Mobile number", "🔵 Google", "👤 Guest"])

    with tab_phone:
        st.text_input("Your name", key="nx_su_name")
        st.text_input("Mobile number with country code", placeholder="+919876543210",
                      key="nx_su_phone")
        st.button("Send OTP", on_click=_nx_send_otp)
        otp = ss.get("nx_otp")
        if otp:
            if otp["sms"]:
                st.success("OTP sent by SMS. It is valid for 5 minutes.")
            else:
                st.info(f"Demo mode (no SMS service connected): your OTP is **{otp['code']}**")
            st.text_input("Enter the 6-digit OTP", key="nx_su_code", max_chars=6)
            st.button("Verify and sign up", on_click=_nx_verify_otp)
        if ss.get("nx_login_msg"):
            st.error(ss.nx_login_msg)

    with tab_google:
        if hasattr(st, "login"):
            def _google_login():
                try:
                    st.login()
                except Exception:
                    st.session_state.nx_google_err = True
            st.button("Continue with Google", on_click=_google_login)
            if ss.get("nx_google_err"):
                st.warning("Google login is not set up yet. Add an [auth] section to "
                           ".streamlit/secrets.toml (see the setup notes).")
        else:
            st.warning("Google login needs Streamlit 1.42 or newer: pip install -U streamlit")

    with tab_guest:
        st.caption("Guest chats are not saved after you close the page.")
        st.button("Continue as guest", on_click=_nx_start,
                  args=({"uid": None, "name": "Guest", "method": "guest", "contact": ""},))
    st.stop()


# ---------- chats ----------

def _nx_get(cid):
    return next((c for c in _nx_state().nx_chats if c["id"] == cid), None)


def _nx_save_current():
    ss = _nx_state()
    chat = _nx_get(ss.nx_active) if ss.nx_active else None
    if chat is not None:
        chat["messages"] = list(ss.messages)


def _nx_open(cid):
    ss = _nx_state()
    _nx_save_current()
    ss.messages = list(_nx_get(cid)["messages"])
    ss.nx_active = cid
    ss.chat_started = True


def _nx_ask(text):
    st.session_state.pending_prompt = text


def _nx_pin(cid):
    c = _nx_get(cid)
    c["pinned"] = not c["pinned"]


def _nx_archive(cid):
    c = _nx_get(cid)
    c["archived"] = not c["archived"]
    ss = _nx_state()
    if c["archived"] and ss.nx_active == cid:
        ss.messages, ss.nx_active = [], None


def _nx_delete(cid):
    ss = _nx_state()
    ss.nx_chats = [c for c in ss.nx_chats if c["id"] != cid]
    if ss.nx_active == cid:
        ss.messages, ss.nx_active = [], None


def _nx_rename(cid):
    new = st.session_state.get(f"nx_rn_{cid}", "").strip()
    if new:
        _nx_get(cid)["title"] = new[:28]


def _nx_chat_text(chat):
    lines = []
    for m in chat["messages"]:
        who = "You" if m["role"] == "user" else "Nexa AI"
        lines.append(f"{who}:\n{m['content']}\n")
    return "\n".join(lines)


def _nx_matches(chat, q):
    q = q.lower()
    return q in chat["title"].lower() or any(q in m["content"].lower() for m in chat["messages"])


def nx_sidebar_chats():
    """Real chat list with search, pin, rename, download, archive and delete."""
    ss = _nx_state()
    st.sidebar.markdown(NX_CSS, unsafe_allow_html=True)
    ss.nx_seen = len(ss.messages)
    # The original "New Chat" button empties the messages: detect that.
    if not ss.messages and ss.nx_active and not ss.get("pending_prompt"):
        ss.nx_active = None

    q = st.sidebar.text_input("Search chats", key="nx_q", placeholder="🔍 Search chats...",
                              label_visibility="collapsed").strip()
    live = [c for c in ss.nx_chats if not c["archived"] and (not q or _nx_matches(c, q))]
    live.sort(key=lambda c: not c["pinned"])
    if not live:
        st.sidebar.caption("No matching chats." if q else "No chats yet. Send a message to start one.")

    for c in live:
        cid = c["id"]
        with st.sidebar:
            a, b = st.columns([5, 1])
            mark = "▸ " if cid == ss.nx_active else ("📌 " if c["pinned"] else "💬 ")
            a.button(mark + c["title"], key=f"nx_o_{cid}", on_click=_nx_open,
                     args=(cid,), use_container_width=True)
            with b.popover("⋯"):
                st.text_input("Rename", value=c["title"], key=f"nx_rn_{cid}")
                st.button("✏️ Save name", key=f"nx_sv_{cid}", on_click=_nx_rename, args=(cid,))
                st.download_button("⬇️ Download / Share", _nx_chat_text(c),
                                   file_name=f"nexa_chat_{cid}.txt", key=f"nx_dl_{cid}")
                st.button("📌 Unpin" if c["pinned"] else "📌 Pin", key=f"nx_pn_{cid}",
                          on_click=_nx_pin, args=(cid,))
                st.button("📦 Archive", key=f"nx_ar_{cid}", on_click=_nx_archive, args=(cid,))
                st.button("🗑️ Delete", key=f"nx_de_{cid}", on_click=_nx_delete, args=(cid,))

    archived = [c for c in ss.nx_chats if c["archived"]]
    if archived:
        with st.sidebar.expander(f"📦 Archived ({len(archived)})"):
            for c in archived:
                st.caption(c["title"])
                x, y = st.columns(2)
                x.button("Restore", key=f"nx_ur_{c['id']}", on_click=_nx_archive, args=(c["id"],))
                y.button("Delete", key=f"nx_ud_{c['id']}", on_click=_nx_delete, args=(c["id"],))


# ---------- settings ----------

def nx_sidebar_settings():
    """Working settings: they change the real AI call."""
    _nx_state()
    st.sidebar.selectbox("🤖 AI model", NX_MODELS, key="nx_model")
    st.sidebar.slider("🎨 Creativity", 0.0, 1.5, step=0.1, key="nx_temp",
                      help="Low = precise, high = creative")
    st.sidebar.slider("📏 Max reply length", 256, 4096, step=256, key="nx_max")
    st.sidebar.selectbox("🗣️ Answer style", list(NX_STYLES), key="nx_style")


# ---------- files, images, voice ----------

def _nx_read_file(f):
    name, data = f.name, f.getvalue()
    ext = name.lower().rsplit(".", 1)[-1]
    try:
        if ext in ("png", "jpg", "jpeg", "webp"):
            if len(data) > 3_500_000:
                return "[Image is larger than 3.5 MB. Please use a smaller image.]"
            mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
            url = f"data:{mime};base64,{base64.b64encode(data).decode()}"
            client = Groq(api_key=get_api_key())
            r = client.chat.completions.create(
                model=NX_VISION_MODEL, max_completion_tokens=800,
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": "Describe this image in detail. "
                     "Transcribe any visible text exactly."},
                    {"type": "image_url", "image_url": {"url": url}}]}])
            return "Image description (from a vision model):\n" + r.choices[0].message.content
        if ext == "pdf":
            from pypdf import PdfReader
            text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
            return text.strip() or "[No readable text found. This PDF may be a scanned image.]"
        if ext == "docx":
            import docx
            d = docx.Document(io.BytesIO(data))
            rows = [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows]
            return "\n".join([p.text for p in d.paragraphs] + rows)
        if ext == "pptx":
            from pptx import Presentation
            out = []
            for i, slide in enumerate(Presentation(io.BytesIO(data)).slides, 1):
                out.append(f"--- Slide {i} ---")
                out += [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]
            return "\n".join(out)
        return data.decode("utf-8", errors="ignore")
    except ImportError as e:
        return f"[Missing library: {e.name}. Run: pip install pypdf python-docx python-pptx]"
    except Exception as e:
        return f"[Could not read {name}: {e}]"


def _nx_transcribe(audio):
    client = Groq(api_key=get_api_key())
    r = client.audio.transcriptions.create(
        file=("voice.wav", audio.getvalue()), model=NX_STT_MODEL)
    return (r.text or "").strip()


def nx_sidebar_tools():
    """Voice input, file attach and profile at the bottom of the sidebar."""
    ss = _nx_state()
    st.sidebar.divider()

    with st.sidebar.popover("🎤 Voice input", use_container_width=True):
        if not hasattr(st, "audio_input"):
            st.warning("Voice needs Streamlit 1.39 or newer: pip install -U streamlit")
        else:
            audio = st.audio_input("Record, then stop", key=f"nx_mic_{ss.nx_mic_ver}")
            if audio is not None:
                with st.spinner("Listening..."):
                    try:
                        text = _nx_transcribe(audio)
                    except Exception:
                        text = None
                        st.error("Could not transcribe. Check your API key and microphone.")
                if text:
                    ss.pending_prompt = text
                    ss.nx_mic_ver += 1
                    st.rerun()
                elif text == "":
                    st.warning("I could not hear anything. Please try again.")

    with st.sidebar.popover("📎 Attach files", use_container_width=True):
        st.file_uploader("Images, PDF, Word, PowerPoint, text or code",
                         type=["png", "jpg", "jpeg", "webp", "pdf", "docx", "pptx",
                               "txt", "py", "java", "md", "csv", "json"],
                         accept_multiple_files=True, key=f"nx_file_{ss.nx_file_ver}")
        st.caption("Files are read and added to your next message.")

    auth = ss.get("nx_auth") or {}
    av = ss.nx_avatar
    badge = html.escape(ss.nx_user[:2].upper() if av == "Initials" else av)
    st.sidebar.markdown(
        f'<div class="nx-profile"><div class="nx-av">{badge}</div>'
        f'<div><b>{html.escape(ss.nx_user)}</b><br>'
        f'<span>Free plan · {html.escape(auth.get("method", "guest"))}</span></div></div>',
        unsafe_allow_html=True)

    def _save_profile():
        uid = _nx_uid()
        if uid:
            users = _nx_read("users.json", {})
            users[uid] = {"name": st.session_state.nx_user.strip() or "User",
                          "avatar": st.session_state.nx_avatar}
            _nx_write("users.json", users)

    with st.sidebar.popover("👤 Edit profile", use_container_width=True):
        st.text_input("Display name", key="nx_user")
        st.selectbox("Avatar", NX_AVATARS, key="nx_avatar")
        if auth.get("contact"):
            st.caption(f"Signed in with {auth['method']}: {auth['contact']}")
        else:
            st.caption("Guest profile. Sign in to keep your chats.")
        st.button("💾 Save profile", on_click=_save_profile)
        st.button("🚪 Sign out", on_click=_nx_logout)


# ---------- main page helpers ----------

def nx_welcome_suggestions():
    """Clickable starter ideas on an empty chat."""
    ss = _nx_state()
    ss.nx_box = None
    if ss.messages:
        return
    box = st.empty()
    ss.nx_box = box
    with box.container():
        st.caption("Try one of these:")
        cols = st.columns(2)
        for i, text in enumerate(NX_SUGGESTIONS):
            cols[i % 2].button(text, key=f"nx_s{i}", on_click=_nx_ask,
                               args=(text,), use_container_width=True)


def nx_finalize_prompt(prompt):
    """Handles suggestion / voice prompts and attached files; returns the final prompt."""
    ss = _nx_state()
    if not prompt and ss.get("pending_prompt"):
        prompt = ss.pop("pending_prompt")
    if prompt:
        if ss.get("nx_box") is not None:
            ss.nx_box.empty()
        files = ss.get(f"nx_file_{ss.nx_file_ver}") or []
        if files:
            with st.spinner("Reading your files..."):
                parts = [f"📎 {f.name}:\n```\n{_nx_read_file(f)[:12000]}\n```" for f in files]
            prompt += "\n\n" + "\n\n".join(parts)
            ss.nx_file_ver += 1
    return prompt


def nx_sync():
    """Run at the very end: saves the active chat and refreshes the sidebar."""
    ss = _nx_state()
    if ss.messages:
        if not ss.nx_active:
            first = next((m["content"] for m in ss.messages if m["role"] == "user"), "")
            title = (first.strip().splitlines() or ["New chat"])[0][:28]
            cid = uuid.uuid4().hex[:8]
            ss.nx_chats.insert(0, {"id": cid, "title": title, "messages": [],
                                   "pinned": False, "archived": False})
            ss.nx_active = cid
        _nx_save_current()
    _nx_persist()
    if (ss.messages and len(ss.messages) != ss.get("nx_seen", 0)
            and ss.messages[-1]["role"] == "assistant"):
        st.rerun()


nx_login_gate()  # ADDED


# =====================================
# SIDEBAR
# =====================================

st.sidebar.title("🤖 Nexa AI")

st.sidebar.caption("Your personal AI assistant")

if st.sidebar.button(
    "➕ New Chat",
    use_container_width=True
):

    st.session_state.chat_started = True
    st.session_state.messages = []

    st.rerun()


st.sidebar.divider()

st.sidebar.subheader("Recent Chats")

nx_sidebar_chats()  # ADDED (real chats replace the 3 fixed sample lines)

st.sidebar.divider()

st.sidebar.subheader("⚙️ Settings")

nx_sidebar_settings()  # ADDED (working settings replace the 2 fixed text lines)

st.sidebar.divider()

st.sidebar.caption("Powered by Groq AI")

# CLOUD BACKEND STATUS (added by the Firebase integration)
try:
    import firebase_backend as _nx_fb
    _nx_bs = _nx_fb.status()
    if _nx_bs.get("connected"):
        st.sidebar.caption("☁️ Firebase: connected")
    else:
        st.sidebar.caption("📁 Firebase: offline mode (local backup)")
except Exception:
    st.sidebar.caption("☁️ Firebase: local only")

nx_sidebar_tools()  # ADDED


# =====================================
# MAIN PAGE
# =====================================

st.title("🤖 Nexa AI")

st.caption("Your intelligent AI assistant")


if st.session_state.chat_started:
    st.success("Your conversation is active!")

else:
    st.write(
        "Welcome to Nexa AI! "
        "Start a new conversation below."
    )


nx_welcome_suggestions()  # ADDED


# =====================================
# DISPLAY CHAT HISTORY
# =====================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# =====================================
# CHAT INPUT
# =====================================

prompt = st.chat_input(
    "Message Nexa AI..."
)


MODEL_NAME = st.session_state.nx_model  # ADDED (settings)
SYSTEM_PROMPT = SYSTEM_PROMPT + NX_STYLES[st.session_state.nx_style]  # ADDED (settings)

prompt = nx_finalize_prompt(prompt)  # ADDED

if prompt:

    st.session_state.chat_started = True

    # STORE USER MESSAGE

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    # DISPLAY USER MESSAGE

    with st.chat_message("user"):

        st.markdown(prompt)


    # GET REAL AI RESPONSE

    with st.chat_message("assistant"):

        with st.spinner("Nexa AI is thinking..."):

            try:

                response = get_ai_response(
                    st.session_state.messages
                )

                # STORE AI RESPONSE

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })

                # DISPLAY AI RESPONSE

                st.markdown(response)

            except ValueError as error:

                st.error(str(error))

            except Exception:

                st.error(
                    "Sorry! Nexa AI couldn't connect to "
                    "the AI service. Please check your "
                    "API key and internet connection, "
                    "then try again."
                )


# =====================================
# FOOTER
# =====================================

st.divider()

st.caption(
    "🤖 Nexa AI | Powered by Groq | "
    "AI responses may occasionally contain mistakes."
)


nx_sync()  # ADDED
