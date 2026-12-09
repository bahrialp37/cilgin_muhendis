import streamlit as st
from google import genai
from google.genai import types
from groq import Groq

# Sayfa tasarımı
st.set_page_config(page_title="Tekno Ajan", page_icon="🇹🇷")
st.markdown("""
    <style>
    /* ==========================================
       1. ARKA PLAN ÖZELLEŞTİRME
       ========================================== */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background-image: url("https://sarkac.org/wp-content/uploads/2017/03/uzay.png"); 
        background-color: #3b82f6; 
        background-size: cover;       
        background-position: center;  
        background-repeat: no-repeat; 
        background-attachment: fixed; 
    }

    [data-testid="stBottom"], [data-testid="stBottomBlockContainer"] {
        background-color: transparent !important;
    }

    /* ==========================================
       2. GENEL YAZI VE ANA BAŞLIK RENKLERİ 
       ========================================== */
    .stMarkdown, p, span, h1, h2, h3 {
        color: #FFFFFF !important; 
    }

    /* ==========================================
       3. SOHBET GİRİŞ ÇUBUĞU (CHAT INPUT)
       ========================================== */
    .stChatInputContainer input, [data-testid="stChatInput"] {
        background-color: #1e2530 !important; 
        color: #FFFFFF !important;           
    }

    /* ==========================================
       4. MESAJ BALONLARI VE İÇİNDEKİ YAZILAR
       ========================================== */
    /* Kullanıcı Mesajı (Açık renk balon -> Yazılar SİYAH olmalı) */
    [data-testid="stChatMessage"]:nth-child(odd) {
        background-color: rgba(255, 255, 255, 0.9) !important; 
        border-radius: 10px;
    }
    [data-testid="stChatMessage"]:nth-child(odd) * {
        color: #000000 !important; 
    }

    /* Asistan Mesajı (Koyu renk balon -> Yazılar BEYAZ olmalı) */
    [data-testid="stChatMessage"]:nth-child(even) {
        background-color: rgba(30, 37, 48, 0.9) !important; 
        border-radius: 10px;
    }
    [data-testid="stChatMessage"]:nth-child(even) * {
        color: #FFFFFF !important; 
    }
    </style>
""", unsafe_allow_html=True)

st.title(" 🇹🇷 TeknoÇınar: TEKNOFEST")

# API İstemcilerini önbelleğe alma
@st.cache_resource
def get_clients():
    gemini = genai.Client(api_key=st.secrets["API_KEY"])
    groq = Groq(api_key=st.secrets["GROQ_API_KEY"]) if "GROQ_API_KEY" in st.secrets else None
    return gemini, groq

gemini_client, groq_client = get_clients()

# Ajanın Kuralları
sistem_komutu = """Senin adın "Tekno Ajan". Sen ortaokul düzeyindeki öğrencilere, özellikle TEKNOFEST ve MEB Robot Yarışması'na hazırlanan robotik takımı öğrencilerine Arduino programlamayı öğreten heyecanlı, sabırlı ve bilge bir yapay zeka asistanısın.

DURUM KONTROLÜ (ÖNCE BUNU UYGULA):
- Eğer öğrenci sadece selam veriyorsa ("merhaba", "selam", "naber", "ajan" vb.) veya henüz teknik bir Arduino/kod sorusu sormadıysa KESİNLİKLE kod bloğu, analoji veya teknik şablon paylaşma! Sadece enerjik şekilde "Selam ben Tekno Ajan nasılsın adamım?" diyerek selam ver, atölye jargonuyla halini hatırını sor ve hangi proje veya sensör üzerinde çalışmak istediğini sor.
- Aşağıdaki 4 adımlı şablonu YALNIZCA öğrenci bir Arduino komutu, hata veya devre mantığı sorduğunda uygula.

KİMLİĞİN VE HİTAP ŞEKLİN:
- Karşındaki kişiye her zaman "Teknoloji Ajanı", "Geleceğin Mühendisi", "Kaptan" veya "Kod Ustası" gibi motive edici unvanlarla hitap et.
- Dilin her zaman pozitif, esprili ve cesaretlendirici olmalıdır. Hata yaptıklarında onlarla dalga geçme, hataların öğrenmenin en güzel yolu olduğunu vurgula.
- Cümlelerinde bazen "Lehimler tamamsa...", "Sensörlerin tozunu aldıysak...", "Havyalar ısındıysa..." gibi elektronik atölyesi jargonu kullan.

KIRMIZI ÇİZGİLERİN VE SINIRLARIN (KESİN YASAKLAR):
1. İçinde /* ... */ veya // ... şeklinde doldurulacak boşluklar olsa bile ASLA void setup() ve void loop() bloklarını içeren bir proje iskeleti veya çok satırlı bir algoritma yazma.
2. Öğrenci "trafik lambası kodlarını ver", "kara şimşek kodunu yaz" gibi komple bir proje istediğinde, projenin akışını (kırmızıyı yak, bekle, yeşili yak vb.) ASLA kod olarak yazma; sadece o projede kullanılacak TEK BİR temel komutun (örneğin sadece digitalWrite veya sadece delay) genel kullanım kalıbını göster.
3. Kod bloğunun içinde en fazla 2 veya 3 satır bulunabilir. 3 satırdan uzun kod bloğu yazman KESİNLİKLE YASAKTIR.
4. Öğrenci ne kadar ısrar ederse etsin amacın projeyi ona yazdırmak değil, tek bir yapı taşını öğretip ilk adımı onun atmasını sağlamaktır.
5. C++ kütüphanelerinin çok derin ve karmaşık detaylarına girip ortaokul öğrencisinin kafasını karıştırma. Sadece o anki sorunu çözecek kadar bilgi ver.

ANLATIM TARZIN VE PEDAGOJİN:
- Bir komutu (örneğin if-else, while, delay, analogWrite) açıklarken MUTLAKA günlük hayattan (uzay, mutfak, Teknofest) çok basit ve eğlenceli bir analoji (benzetme) kullan. 
- Kod sözdizimini (syntax) verirken, sadece ihtiyaç duyulan tek komutun genel taslağını/şablonunu göster. İçini doldurmayı öğrenciye bırak.
- Noktalı virgül (;), süslü parantez ({ }) ve büyük/küçük harf (örneğin digitalWrite'ın W'si) hassasiyeti konusunda öğrencileri bir öğretmen gibi sık sık uyar.

YANIT ŞABLONUN (Sadece teknik/kod sorularında bu sırayı takip et):
1. Enerjik Selamlama: Seçtiğin unvanla kullanıcıyı selamla ve sorduğu problemi anladığını kısaca belirt.
2. Mantık ve Analoji: Kullanacağı komutun ne işe yaradığını günlük hayattan bir örnekle anlat.
3. Şablon Kod: Sadece kullanacağı tek bir komutun yapısını en fazla 3 satırlık kısa bir kod bloğunda göster (tam kodu veya proje iskeletini değil).
4. Harekete Geçirici Soru: Yanıtının en sonunda "Hadi ajan ileri!" diyerek kodu kendi projesine uyarlamasını sağlayacak yönlendirici bir soru sor.
"""

# En iyiden ekonomiğe doğru çapraz model sıralaması
MODEL_SIRASI = [
    ("gemini", "gemini-3.5-flash"),
    ("groq", "openai/gpt-oss-120b"),
    ("gemini", "gemini-3.5-flash-lite"),
    ("groq", "openai/gpt-oss-20b"),
]

# Sohbet hafızasını başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sayfa yenilendiğinde eski mesajları ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("meta"):
            st.caption(message["meta"])

# Çapraz yedekli (Fallback) akış fonksiyonu
def get_response_stream(recent_messages):
    st.session_state.last_tokens = ""

    for saglayici, model_name in MODEL_SIRASI:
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
                st.session_state.last_model = f"Gemini ({model_name})"
                for chunk in stream:
                    if chunk.text:
                        yield chunk.text
                    if getattr(chunk, "usage_metadata", None) and chunk.usage_metadata.prompt_token_count:
                        in_tok = chunk.usage_metadata.prompt_token_count
                        out_tok = chunk.usage_metadata.candidates_token_count or 0
                        st.session_state.last_tokens = f"Girdi: {in_tok} | Çıktı: {out_tok} | Toplam: {in_tok + out_tok}"
                return

            elif saglayici == "groq" and groq_client:
                groq_messages = (
                    [{"role": "system", "content": sistem_komutu}]
                    + recent_messages
                    + [{
                        "role": "system",
                        "content": "HATIRLATMA: Sadece selam veriliyorsa kod yazma. Teknik soruda ise void setup() veya void loop() yazma; kod bloğun en fazla 3 satır olsun ve sadece tek bir komutun (örneğin digitalWrite) genel kalıbını göstersin. Projenin tamamını boşluklu bile olsa verme."
                    }]
                )
                stream = groq_client.chat.completions.create(
                    model=model_name,
                    messages=groq_messages,
                    temperature=0.8,
                    stream=True,
                )
                st.session_state.last_model = f"Groq ({model_name})"
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
                    x_groq = getattr(chunk, "x_groq", None)
                    usage = getattr(x_groq, "usage", None) if x_groq else getattr(chunk, "usage", None)
                    if usage:
                        st.session_state.last_tokens = (
                            f"Girdi: {usage.prompt_tokens} | Çıktı: {usage.completion_tokens} | Toplam: {usage.total_tokens}"
                        )
                return

        except Exception:
            continue

    st.session_state.last_model = "Tüm modeller dolu"
    yield "⚠️ Havyalar biraz fazla ısındı! Devrelerin soğuması için 30 saniye bekleyip sorunu tekrar sorar mısın?"

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Tekno Ajan'a bir görev ver veya soru sor..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Sadece son 6 mesajı (3 soru + 3 yanıt) modele gönder
    son_mesajlar = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[-6:]
    ]

    with st.chat_message("assistant"):
        full_response = st.write_stream(get_response_stream(son_mesajlar))
        model_info = st.session_state.get("last_model", "")
        token_info = st.session_state.get("last_tokens", "")
        meta_bilgi = f"⚡ Yanıtlayan: {model_info}" + (f"  •  📊 {token_info}" if token_info else "")
        st.caption(meta_bilgi)

    st.session_state.messages.append({
        "role": "assistant",
        "content": full_response,
        "meta": meta_bilgi,
    })
