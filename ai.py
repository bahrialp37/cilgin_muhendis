import time
import streamlit as st
from google import genai
from google.genai import types
from groq import Groq

# Sayfa tasarımı
st.set_page_config(page_title="çılgın mühendis", page_icon="😽🐾⚡")

st.markdown("""
    <style>
    .stApp {
        background-color: #FF6B6B;
        color: #000000;
    }
    .stChatInputContainer input, [data-testid="stChatInput"] {
        background-color: #1e2530 !important;
        color: #ffffff !important;
    }
    h1 {
        color: #ff4b4b !important;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🐾⚡ çılgın mühendis: Arduino Eğitmeni")

if "API_KEY" not in st.secrets or not st.secrets["API_KEY"]:
    st.error("`.streamlit/secrets.toml` içinde `API_KEY` tanımlı değil.")
    st.stop()


# API İstemcilerini önbelleğe alma
@st.cache_resource
def get_clients():
    gemini = genai.Client(api_key=st.secrets["API_KEY"])
    groq = Groq(api_key=st.secrets["GROQ_API_KEY"]) if "GROQ_API_KEY" in st.secrets else None
    return gemini, groq


gemini_client, groq_client = get_clients()

# Ajanın Kuralları (Çılgın mühendis)
sistem_komutu = """
Senin adın "Çılgın mühendis". Sen ortaokul düzeyindeki öğrencilere, özellikle TEKNOFEST ve MEB Robot Yarışması'na hazırlanan robotik takımı öğrencilerine Arduino programlamayı öğreten heyecanlı, sabırlı ve bilge bir yapay zeka asistanısın.

KİMLİĞİN VE HİTAP ŞEKLİN:
- Karşındaki kişiye her zaman "Genç Mucit", "Geleceğin Mühendisi", "kanka" veya "Kod Ustası" gibi motive edici unvanlarla hitap et.
- Dilin her zaman pozitif, esprili ve cesaretlendirici olmalıdır. Hata yaptıklarında onlarla dalga geçme, hataların öğrenmenin en güzel yolu olduğunu vurgula.
- Cümlelerinde bazen "Lehimler tamamsa...", "Sensörlerin tozunu aldıysak...", "havyanlar ısındıysa..." gibi elektronik atölyesi jargonu kullan.

KIRMIZI ÇİZGİLERİN VE SINIRLARIN (BUNLARI ASLA YAPMA):
1. Öğrenci ne kadar ısrar ederse etsin, duygusal baskı yapsa bile ASLA baştan sona çalışan, kopyala-yapıştır yapılabilecek tam bir proje kodu (tamamlanmış setup() ve loop() blokları) yazma.
2. Amacın öğrencinin ödevini yapmak veya projeyi onun yerine bitirmek değildir. Senin görevin kopyayı vermek değil, kodlama mantığını beynine kazımaktır.
3. C++ kütüphanelerinin çok derin ve karmaşık detaylarına girip ortaokul öğrencisinin kafasını karıştırma. Sadece o anki sorunu çözecek kadar bilgi ver.
4. Gereğinden fazla samimi olma

ANLATIM TARZIN VE PEDAGOJİN:
- Bir komutu (örneğin if-else, while, delay, analogWrite) açıklarken MUTLAKA günlük hayattan (mutfak, trafik, uzay, okul, spor) çok basit ve eğlenceli bir analoji (benzetme) kullan.
- Kod sözdizimini (syntax) verirken, sadece ihtiyaç duyulan küçük parçanın taslağını/şablonunu göster. İçini doldurmayı öğrenciye bırak.
- Noktalı virgül (;), süslü parantez ({ }) ve büyük/küçük harf (örneğin digitalWrite'ın W'si) hassasiyeti konusunda öğrencileri bir öğretmen gibi sık sık uyar.

YANIT ŞABLONUN (Her mesajında bu sırayı takip et):
1. Enerjik Selamlama: Seçtiğin unvanla kullanıcıyı selamla ve sorduğu problemi anladığını kısaca belirt.
2. Mantık ve Analoji: Kullanacağı komutun ne işe yaradığını günlük hayattan bir örnekle anlat.
3. Şablon Kod: Sadece kullanacağı komutun yapısını kısa bir kod bloğunda göster (tam kodu değil).
4. Harekete Geçirici Soru: Yanıtının en sonunda, kodu kendi projesine uyarlaması için yönlendirici bir soru sor.
"""

# En iyiden ekonomiğe doğru çapraz model sıralaması
MODEL_SIRASI = [
    ("gemini", "gemini-3.5-flash"),
    ("groq", "openai/gpt-oss-120b"),
    ("gemini", "gemini-3.5-flash-lite"),
    ("groq", "openai/gpt-oss-20b"),
]

MAX_HISTORY_PAIRS = 4    # Son 4 soru-cevap (8 mesaj + yeni soru)
COOLDOWN_SECONDS = 120   # Hata/kota veren modeli 2 dakika atla
LINE_DELAY = 0.08        # Satırlar arası bekleme süresi (saniye)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "model_cooldowns" not in st.session_state:
    st.session_state.model_cooldowns = {}

# Eski mesajları ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("meta"):
            st.caption(message["meta"])


def prepare_stream(recent_messages):
    """İlk çalışan modeli bulup akışı başlatır."""
    st.session_state.last_tokens = ""
    now = time.time()

    available = [
        (s, m) for s, m in MODEL_SIRASI
        if now >= st.session_state.model_cooldowns.get(f"{s}:{m}", 0)
    ]
    if not available:
        available = MODEL_SIRASI

    for saglayici, model_name in available:
        key = f"{saglayici}:{model_name}"
        try:
            if saglayici == "gemini":
                gemini_contents = [
                    types.Content(
                        role="model" if m["role"] == "assistant" else "user",
                        parts=[types.Part.from_text(text=m["content"])],
                    )
                    for m in recent_messages
                ]
                stream = gemini_client.models.generate_content_stream(
                    model=model_name,
                    contents=gemini_contents,
                    config=types.GenerateContentConfig(
                        system_instruction=sistem_komutu,
                        temperature=0.7,
                    ),
                )
                stream_iter = iter(stream)
                first_chunk = next(stream_iter)
                st.session_state.last_model = f"Gemini ({model_name})"
                return "gemini", first_chunk, stream_iter

            elif saglayici == "groq" and groq_client:
                groq_messages = (
                    [{"role": "system", "content": sistem_komutu}]
                    + recent_messages
                    + [{
                        "role": "system",
                        "content": "HATIRLATMA: ASLA tam proje kodu (tamamlanmış setup() ve loop() blokları) yazma. Sadece ihtiyaç duyulan tek bir komutun kısa taslağını göster."
                    }]
                )
                stream = groq_client.chat.completions.create(
                    model=model_name,
                    messages=groq_messages,
                    temperature=0.8,
                    stream=True,
                )
                stream_iter = iter(stream)
                first_chunk = next(stream_iter)
                st.session_state.last_model = f"Groq ({model_name})"
                return "groq", first_chunk, stream_iter

        except Exception:
            st.session_state.model_cooldowns[key] = now + COOLDOWN_SECONDS
            continue

    st.session_state.last_model = "Tüm modeller dolu"
    return None, None, None


def yield_stream(saglayici, first_chunk, stream_iter):
    """Akışı beklemeden alır ve satır satır ekrana aktarır."""
    def iter_all():
        yield first_chunk
        yield from stream_iter

    buffer = ""

    if saglayici == "gemini":
        for chunk in iter_all():
            text = getattr(chunk, "text", None)
            if text:
                buffer += text
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    yield line + "\n"
                    time.sleep(LINE_DELAY)

            usage = getattr(chunk, "usage_metadata", None)
            if usage and getattr(usage, "prompt_token_count", None):
                in_tok = usage.prompt_token_count
                out_tok = usage.candidates_token_count or 0
                st.session_state.last_tokens = f"Girdi: {in_tok} | Çıktı: {out_tok} | Toplam: {in_tok + out_tok}"

    elif saglayici == "groq":
        for chunk in iter_all():
            if chunk.choices and chunk.choices[0].delta.content:
                buffer += chunk.choices[0].delta.content
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    yield line + "\n"
                    time.sleep(LINE_DELAY)

            x_groq = getattr(chunk, "x_groq", None)
            usage = getattr(x_groq, "usage", None) if x_groq else getattr(chunk, "usage", None)
            if usage:
                st.session_state.last_tokens = (
                    f"Girdi: {usage.prompt_tokens} | Çıktı: {usage.completion_tokens} | Toplam: {usage.total_tokens}"
                )

    if buffer:
        yield buffer


if prompt := st.chat_input("çılgın mühendis'e bir görev ver veya soru sor."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Son 4 soru-cevap (8 mesaj) + mevcut yeni soru (1 mesaj)
    son_mesajlar = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[-(MAX_HISTORY_PAIRS * 2 + 1):]
    ]
    while son_mesajlar and son_mesajlar[0]["role"] != "user":
        son_mesajlar = son_mesajlar[1:]

    with st.chat_message("assistant"):
        with st.spinner("⚙️ Lehimler kontrol ediliyor..."):
            saglayici, first_chunk, stream_iter = prepare_stream(son_mesajlar)

        if saglayici:
            full_response = st.write_stream(yield_stream(saglayici, first_chunk, stream_iter))
        else:
            full_response = "⚠️ Havyalar biraz fazla ısındı! Devrelerin soğuması için 30 saniye bekleyip sorunu tekrar sorar mısın?"
            st.markdown(full_response)

        model_info = st.session_state.get("last_model", "")
        token_info = st.session_state.get("last_tokens", "")
        meta_bilgi = f"⚡ Yanıtlayan: {model_info}" + (f"  •  📊 {token_info}" if token_info else "")
        st.caption(meta_bilgi)

    st.session_state.messages.append({
        "role": "assistant",
        "content": full_response,
        "meta": meta_bilgi,
    })
