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
