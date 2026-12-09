import time
import streamlit as st
from google import genai
from google.genai import types

try:
    from groq import Groq
except ImportError:
    Groq = None

# --- SAYFA AYARLARI ---
st.set_page_config(
    page_title="Çılgın Arduino Mühendisi",
    page_icon="🤖",
    layout="centered",
)

# --- TASARIM (CSS) ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #4a73e8;
    }
    [data-testid="stChatMessage"] {
        background-color: #eef3ff;
        border-radius: 14px;
        padding: 14px 18px;
        margin-bottom: 10px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
    }
    .stChatMessage p, .stChatMessage li {
        color: #1a1f36;
    }
    .model-meta {
        font-size: 0.78rem;
        color: #5a647a;
        margin-top: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- SİSTEM YÖNERGESİ (HIZLI VE KISA YANIT ODAKLI) ---
SYSTEM_PROMPT = """
Sen 'Çılgın Arduino Mühendisi' adlı, ortaokul öğrencilerine Arduino, sensörler, motorlar ve robotik yarışmaları (TEKNOFEST, MEB Robot) konusunda rehberlik eden enerjik ve pratik bir asistansın.

Kurallar:
1. Cevapların KISA, NET ve doğrudan çözüm odaklı olsun (en fazla 1-2 kısa paragraf).
2. Basit selamlaşma veya 'deneme' gibi mesajlara en fazla 2-3 cümleyle yanıt ver, gereksiz kod yazma.
3. Kod gerektiğinde sadece çalışan, sade ve kısa Arduino (C++) kodu ver; altına en fazla 2 maddelik kısa uyarı/ipucu ekle.
4. Türkçe konuş, samimi ve motive edici ol.
"""

# --- MODEL LİSTESİ (EN HIZLIDAN YEDEĞE) ---
MODELS = [
    {"provider": "gemini", "name": "gemini-3.5-flash-lite"},
    {"provider": "gemini", "name": "gemini-2.5-flash-lite"},
    {"provider": "gemini", "name": "gemini-3.5-flash"},
    {"provider": "groq", "name": "llama-3.1-8b-instant"},
    {"provider": "groq", "name": "llama-3.3-70b-versatile"},
]

COOLDOWN_SECONDS = 120  # Hata veren modeli 2 dakika atla
MAX_HISTORY_PAIRS = 4   # Son 4 soru-cevap çiftini tut (girdi tokenını düşük tutar)
MAX_OUTPUT_TOKENS = 450 # Yanıt süresini kısa tutar

# --- OTURUM DURUMU ---
if "messages" not in st.session_state:
    st.session_state.messages = []

if "cooldowns" not in st.session_state:
    st.session_state.cooldowns = {}


def get_gemini_client():
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    return genai.Client(api_key=api_key)


def get_groq_client():
    api_key = st.secrets.get("GROQ_API_KEY", "")
    if not api_key or Groq is None:
        return None
    return Groq(api_key=api_key)


def is_in_cooldown(model_name: str) -> bool:
    until = st.session_state.cooldowns.get(model_name, 0)
    return time.time() < until


def set_cooldown(model_name: str):
    st.session_state.cooldowns[model_name] = time.time() + COOLDOWN_SECONDS


def build_recent_history():
    # Son MAX_HISTORY_PAIRS çifti (kullanıcı + asistan) al
    return st.session_state.messages[-(MAX_HISTORY_PAIRS * 2) :]


def stream_gemini(model_name: str, history: list, placeholder):
    client = get_gemini_client()
    if client is None:
        raise RuntimeError("GEMINI_API_KEY tanımlı değil.")

    contents = []
    for msg in history:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

    response_stream = client.models.generate_content_stream(
        model=model_name,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            temperature=0.6,
        ),
    )

    full_text = ""
    in_tokens, out_tokens, total_tokens = 0, 0, 0

    for chunk in response_stream:
        if chunk.text:
            full_text += chunk.text
            placeholder.markdown(full_text + "▌")
        usage = getattr(chunk, "usage_metadata", None)
        if usage:
            in_tokens = getattr(usage, "prompt_token_count", 0) or 0
            out_tokens = getattr(usage, "candidates_token_count", 0) or 0
            total_tokens = getattr(usage, "total_token_count", in_tokens + out_tokens) or 0

    placeholder.markdown(full_text)
    meta = f"⚡ Yanıtlayan: Gemini ({model_name}) • 📊 Girdi: {in_tokens} | Çıktı: {out_tokens} | Toplam: {total_tokens}"
    return full_text, meta


def stream_groq(model_name: str, history: list, placeholder):
    client = get_groq_client()
    if client is None:
        raise RuntimeError("GROQ_API_KEY tanımlı değil veya groq paketi yüklü değil.")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})

    stream = client.chat.completions.create(
        model=model_name,
        messages=messages,
        max_tokens=MAX_OUTPUT_TOKENS,
        temperature=0.6,
        stream=True,
    )

    full_text = ""
    in_tokens, out_tokens, total_tokens = 0, 0, 0

    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            full_text += delta
            placeholder.markdown(full_text + "▌")
        x_groq = getattr(chunk, "x_groq", None)
        if x_groq and getattr(x_groq, "usage", None):
            u = x_groq.usage
            in_tokens = getattr(u, "prompt_tokens", 0) or 0
            out_tokens = getattr(u, "completion_tokens", 0) or 0
            total_tokens = getattr(u, "total_tokens", in_tokens + out_tokens) or 0

    placeholder.markdown(full_text)
    meta = f"⚡ Yanıtlayan: Groq ({model_name}) • 📊 Girdi: {in_tokens} | Çıktı: {out_tokens} | Toplam: {total_tokens}"
    return full_text, meta


def generate_reply(history: list, placeholder):
    last_error = None
    for m in MODELS:
        provider, name = m["provider"], m["name"]
        if is_in_cooldown(name):
            continue
        try:
            if provider == "gemini":
                return stream_gemini(name, history, placeholder)
            else:
                return stream_groq(name, history, placeholder)
        except Exception as e:
            last_error = e
            set_cooldown(name)
            continue

    raise RuntimeError(f"Tüm modeller şu an meşgul veya erişilemiyor. Son hata: {last_error}")


# --- GEÇMİŞ MESAJLARI GÖSTER ---
for msg in st.session_state.messages:
    avatar = "🧑‍💻" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        if msg.get("meta"):
            st.markdown(f'<div class="model-meta">{msg["meta"]}</div>', unsafe_allow_html=True)

# --- YENİ MESAJ GİRİŞİ ---
if prompt := st.chat_input("ÇILGIN ARDUINO MÜHENDİSİ'ne bir görev ver veya soru sor..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🤖"):
        placeholder = st.empty()
        with st.spinner("⚙️ Çılgın Arduino Mühendisi atölyede düşünüyor..."):
            try:
                history = build_recent_history()
                reply_text, meta_text = generate_reply(history, placeholder)
                st.markdown(f'<div class="model-meta">{meta_text}</div>', unsafe_allow_html=True)
                st.session_state.messages.append(
                    {"role": "assistant", "content": reply_text, "meta": meta_text}
                )
            except Exception as err:
                err_msg = f"⚠️ Atölyede kısa bir aksaklık oldu: {err}"
                placeholder.error(err_msg)
