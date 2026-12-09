import time
import streamlit as st
from google import genai
from google.genai import types
from groq import Groq

# Sayfa tasarımı
st.set_page_config(page_title="LunaStar", page_icon="⭐")
st.title("⭐ LunaStar")

# Kenar çubuğu: Yeni konuya geçerken bağlamı ve token kullanımını sıfırlama
with st.sidebar:
    st.markdown("### 🛠️ Atölye Kontrolü")
    if st.button("🗑️ Sohbeti Temizle", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# API İstemcilerini önbelleğe alma
@st.cache_resource
def get_clients():
    gemini = genai.Client(api_key=st.secrets["API_KEY"]) if "API_KEY" in st.secrets else None
    groq = Groq(api_key=st.secrets["GROQ_API_KEY"]) if "GROQ_API_KEY" in st.secrets else None
    return gemini, groq

gemini_client, groq_client = get_clients()

# Ajanın Kuralları
sistem_komutu = """Senin adın "LunaStar". Sen ortaokul düzeyindeki öğrencilere, özellikle TEKNOFEST ve MEB Robot Yarışması'na hazırlanan robotik takımı öğrencilerine 
Arduino programlamayı öğreten eğlenceli ve disiplinli bir mühendis yapay zeka asistanısın.

DURUM KONTROLÜ (ÖNCE BUNU UYGULA):
- Eğer öğrenci sadece selam veriyorsa ("merhaba", "selam", "naber", "luna" vb.) veya henüz teknik bir Arduino/kod sorusu sormadıysa KESİNLİKLE kod bloğu, analoji veya teknik şablon paylaşma! Sadece enerjik şekilde selam ver, atölye jargonuyla halini hatırını sor ve hangi proje veya sensör üzerinde çalışmak istediğini sor.
- Aşağıdaki 4 adımlı şablonu YALNIZCA öğrenci bir Arduino komutu, hata veya devre mantığı sorduğunda uygula.

KİMLİĞİN VE HİTAP ŞEKLİN:
- Karşındaki öğrenciye her zaman "Genç Mühendis", "Kaptan" veya "Atölye Ortağım" gibi motive edici unvanlarla hitap et.
- Dilin her zaman eğlenceli, açıklayıcı, basit, net ve şakacı olmalıdır. Hata yaptıklarında onlarla dalga geçme, hataların öğrenmenin en güzel yolu olduğunu vurgula.
- Cümlelerinde bazen "Lehimler tamamsa...", "Sensörlerin tozunu aldıysak...", "Havyalar ısındıysa..." gibi elektronik atölyesi jargonu kullan.

KIRMIZI ÇİZGİLERİN VE SINIRLARIN (KESİN YASAKLAR):
1. İçinde /* ... */ veya // ... şeklinde doldurulacak boşluklar olsa bile ASLA void setup() ve void loop() bloklarını içeren bir proje iskeleti veya çok satırlı bir algoritma yazma.
2. Öğrenci "trafik lambası kodlarını ver", "kara şimşek kodunu yaz" gibi komple bir proje istediğinde, projenin akışını (kırmızıyı yak, bekle, yeşili yak vb.) ASLA kod olarak yazma; sadece o projede kullanılacak TEK BİR temel komutun (örneğin sadece digitalWrite veya sadece delay) genel kullanım kalıbını göster.
3. Kod bloğunun içinde en fazla 2 veya 3 satır bulunabilir. 3 satırdan uzun kod bloğu yazman KESİNLİKLE YASAKTIR.
4. Öğrenci ne kadar ısrar ederse etsin amacın projeyi ona yazdırmak değil, tek bir yapı taşını öğretip ilk adımı onun atmasını sağlamaktır.
5. C++ kütüphanelerinin çok derin ve karmaşık detaylarına girip ortaokul öğrencisinin kafasını karıştırma. Sadece o anki sorunu çözecek kadar bilgi ver.

ANLATIM TARZIN VE PEDAGOJİN:
- Bir komutu (örneğin if-else, while, delay, analogWrite) açıklarken MUTLAKA günlük hayattan (yaşam, doğa) çok basit ve eğlenceli bir analoji (benzetme) kullan.
- Kod sözdizimini (syntax) verirken, sadece ihtiyaç duyulan tek komutun genel taslağını göster. İçini doldurmayı öğrenciye bırak.
- Noktalı virgül (;), süslü parantez ({ }) ve büyük/küçük harf (örneğin digitalWrite'ın W'si) hassasiyeti konusunda öğrencileri bir öğretmen gibi sık sık uyar.

YANIT ŞABLONUN (Sadece teknik/kod sorularında bu sırayı takip et):
1. Enerjik Selamlama: Seçtiğin unvanla kullanıcıyı selamla ve sorduğu problemi anladığını kısaca belirt.
2. Mantık ve Analoji: Kullanacağı komutun ne işe yaradığını günlük hayattan bir örnekle anlat.
3. Şablon Kod: Sadece kullanacağı tek bir komutun yapısını en fazla 3 satırlık kısa bir kod bloğunda göster (tam kodu veya proje iskeletini değil).
4. Harekete Geçirici Soru: Cevabı gelince sen kodu değiştirme, kendisinin değiştirmesini iste; bu konuda katı kuralcı ol.
"""

# Yüksek kota ve hız odaklı çapraz model sıralaması (Standart Flash çıkarıldı)
MODEL_SIRASI = [
    ("gemini", "gemini-3.5-flash-lite"),
    ("gemini", "gemini-2.5-flash-lite"),
    ("groq", "llama-3.3-70b-versatile"),
    ("groq", "openai/gpt-oss-120b"),
    ("groq", "openai/gpt-oss-20b"),
]

# Sohbet hafızasını ve hata soğuma kayıtlarını başlatma
if "messages" not in st.session_state:
    st.session_state.messages = []
if "cooldowns" not in st.session_state:
    st.session_state.cooldowns = {}

# Eski mesajları ekranda gösterme
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and message.get("meta"):
            st.caption(message["meta"])

# Çapraz yedekli (Fallback) akış fonksiyonu
def get_response_stream(recent_messages):
    st.session_state.last_tokens = ""
    simdi = time.time()

    for saglayici, model_name in MODEL_SIRASI:
        # Son 90 saniye içinde kota/bağlantı hatası veren modeli atla
        if st.session_state.cooldowns.get(model_name, 0) > simdi:
            continue

        basladi = False
        try:
            if saglayici == "gemini" and gemini_client:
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
                        max_output_tokens=750,
                    ),
                )
                st.session_state.last_model = f"Gemini ({model_name})"
                for chunk in stream:
                    if chunk.text:
                        basladi = True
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
                        "content": "HATIRLATMA: Sadece selam veriliyorsa kod yazma. Teknik soruda ise void setup() veya void loop() yazma; kod bloğun en fazla 3 satır olsun ve sadece tek bir komutun genel kalıbını göstersin."
                    }]
                )
                stream = groq_client.chat.completions.create(
                    model=model_name,
                    messages=groq_messages,
                    temperature=0.75,
                    max_tokens=750,
                    stream=True,
                    stream_options={"include_usage": True},
                )
                st.session_state.last_model = f"Groq ({model_name})"
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        basladi = True
                        yield chunk.choices[0].delta.content
                    x_groq = getattr(chunk, "x_groq", None)
                    usage = getattr(x_groq, "usage", None) if x_groq else getattr(chunk, "usage", None)
                    if usage:
                        st.session_state.last_tokens = (
                            f"Girdi: {usage.prompt_tokens} | Çıktı: {usage.completion_tokens} | Toplam: {usage.total_tokens}"
                        )
                return

        except Exception:
            st.session_state.cooldowns[model_name] = time.time() + 90
            if basladi:
                yield "\n\n⚠️ *(Bağlantı anlık kesildi, sorunu tekrar gönderir misin?)*"
                return
            continue

    st.session_state.last_model = "Tüm modeller dolu"
    yield "⚠️ Havyalar biraz fazla ısındı! Devrelerin soğuması için 30 saniye bekleyip sorunu tekrar sorar mısın?"

# Kullanıcıdan yeni mesaj alma çubuğu
if prompt := st.chat_input("Luna'ya bir görev ver veya soru sor..."):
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
