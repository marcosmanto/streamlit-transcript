import json
import re
import tempfile
from datetime import datetime

import streamlit as st
from faster_whisper import WhisperModel
from pydub import AudioSegment
from streamlit.components.v1 import html

st.set_page_config(
    page_title="WhatsApp Conversation Analyzer",
    page_icon="🎙",
)

if "scroll_event" not in st.session_state:
    st.session_state.scroll_event = 0

if "target" not in st.session_state:
    st.session_state.target = None

if "player_time" not in st.session_state:
    st.session_state.player_time = 0

if "conversation" not in st.session_state:
    st.session_state.conversation = None

if "audio_path" not in st.session_state:
    st.session_state.audio_path = None


st.markdown(
    """
    <h1 style="font-size:2.4rem; margin-bottom:0;">
    🎙 WhatsApp Conversation Analyzer
    </h1>
    <p style="font-size:1.1rem; color:gray;">
    Transcreva múltiplos áudios do WhatsApp e gere uma conversa estruturada.
    </p>
    """,
    unsafe_allow_html=True,
)

st.caption("Envie vários áudios .ogg do WhatsApp e gere uma transcrição estruturada da conversa.")

st.divider()

# -----------------------------
# Modelo Whisper
# -----------------------------

model_size = st.selectbox("Modelo de transcrição", ["tiny", "base", "small", "medium"], index=2)


@st.cache_resource
def load_model(size):

    # device "cuda" - usa GPU (10-20× mais rápido que CPU) / float16 - usa tensor cores da RTX
    return WhisperModel(size, device="cuda", compute_type="float16")


model = load_model(model_size)

# se aparecer "cuda" está usando a GPU
# print(model.model.device)

# -----------------------------
# Upload
# -----------------------------

uploaded_files = st.file_uploader("Envie arquivos .ogg", type=["ogg"], accept_multiple_files=True)

# -----------------------------
# Ordenação automática
# -----------------------------


def extract_order(filename):

    match = re.search(r"at (\d{2})\.(\d{2})\.(\d{2})", filename)

    if match:
        h, m, s = map(int, match.groups())
        return h * 3600 + m * 60 + s

    return 999999


# -----------------------------
# Converter tempo
# -----------------------------


def format_time(seconds):

    m = int(seconds // 60)
    s = int(seconds % 60)

    return f"{m:02d}:{s:02d}"


def extract_datetime(filename):

    match = re.search(r"(\d{4}-\d{2}-\d{2}) at (\d{2})\.(\d{2})\.(\d{2})", filename)

    if match:
        date = match.group(1)
        h = match.group(2)
        m = match.group(3)
        s = match.group(4)

        return datetime.strptime(f"{date} {h}:{m}:{s}", "%Y-%m-%d %H:%M:%S")

    return datetime.max


def extract_time_str(filename):

    dt = extract_datetime(filename)

    if dt != datetime.max:
        return dt.strftime("%H:%M:%S")

    return "??:??:??"


# -----------------------------
# Concatenação de áudios
# -----------------------------
def concatenate_audios(files_sorted):

    combined = AudioSegment.empty()

    offsets = []
    current_offset = 0

    for file in files_sorted:
        audio = AudioSegment.from_file(file)

        duration = len(audio) / 1000

        offsets.append(
            {"file": file.name, "start": current_offset, "end": current_offset + duration}
        )

        combined += audio
        current_offset += duration

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")

    combined.export(tmp.name, format="wav")

    return tmp.name, offsets


# ----------------------------
# BLOCO DE PROCESSAMENTO
# ----------------------------
if uploaded_files and st.button("🚀 Processar conversa"):
    # 1️⃣ ordenar arquivos
    files_sorted = sorted(uploaded_files, key=lambda x: extract_datetime(x.name))

    progress = st.progress(0, text="Transcrevendo áudios...")

    # 2️⃣ concatenar áudios
    audio_path, offsets = concatenate_audios(files_sorted)

    progress.progress(0.3, text="Transcrevendo conversa completa...")

    # 4️⃣ separar segmentos por áudio
    segments, info = model.transcribe(
        audio_path,
        beam_size=5,
        vad_filter=True,
    )

    segments = list(segments)

    conversation = []

    # redistribuir segmentos para cada áudio
    for seg in segments:
        for idx, off in enumerate(offsets):
            if off["start"] <= seg.start < off["end"]:
                absolute_time = seg.start
                relative_time = seg.start - off["start"]

                conversation.append(
                    {
                        "audio_index": idx + 1,
                        "file": off["file"],
                        "time": relative_time,
                        "absolute_time": absolute_time,
                        "text": seg.text.strip(),
                    }
                )

                break

    progress.progress(1.0, text="Transcrição finalizada")

    st.session_state.conversation = conversation
    st.session_state.audio_path = audio_path

# ----------------------------
# BLOCO DE RENDERIZAÇÃO
# ----------------------------
if st.session_state.conversation and st.session_state.audio_path:
    conversation = st.session_state.conversation
    audio_path = st.session_state.audio_path

    st.divider()
    st.subheader("🎧 Áudio completo da conversa")

    st.markdown(
        """
    <style>

    .transcript-line {
        padding: 4px 6px;
        border-radius: 6px;
    }

    .transcript-active {
        background: #ffe08a;
        font-weight: 600;
    }

    </style>
    """,
        unsafe_allow_html=True,
    )

    st.markdown('<div id="player"></div>', unsafe_allow_html=True)

    with open(audio_path, "rb") as f:
        st.audio(
            f.read(),
            start_time=st.session_state.player_time,
            autoplay=st.session_state.scroll_event > 0,
        )

    # conversation = sorted(conversation, key=lambda x: (extract_datetime(x["file"]), x["time"]))

    # ✔ isso usa o tempo real na conversa concatenada.
    conversation = sorted(conversation, key=lambda x: x["absolute_time"])

    # -----------------------------
    # Gerar outputs
    # -----------------------------

    txt_output = ""
    md_output = ""
    json_output = json.dumps(conversation, indent=2, ensure_ascii=False)

    current_audio = None
    current_day = None

    # 5️⃣ gerar output

    for item in conversation:
        audio_index = item["audio_index"]
        filename = item["file"]

        audio_date = extract_datetime(filename).date()

        if current_day != audio_date:
            day_header = f"📅 {audio_date.strftime('%d/%m/%Y')}"

            txt_output += f"\n{day_header}\n"
            md_output += f"\n## {day_header}\n\n"

            st.markdown(f"## {day_header}")

            current_day = audio_date

        if current_audio != audio_index:
            time_str = extract_time_str(filename)

            header = f"🎧 Áudio {audio_index} — {time_str}"

            txt_output += f"\n{header}\n"
            md_output += f"\n### {header}\n\n"

            st.markdown(f"### {header}")

            current_audio = audio_index

        t = format_time(item["time"])
        text = item["text"]

        txt_output += f"[{t}] {text}\n"
        md_output += f"**[{t}]** {text}\n\n"

        col1, col2 = st.columns([2.5, 10])

        with col1:
            if st.button(f"▶ {t}", key=f"jump_{item['absolute_time']}", use_container_width=True):
                st.session_state.target = "player"
                st.session_state.scroll_event += 1
                st.session_state.player_time = int(item["absolute_time"])
                st.rerun()

        with col2:
            st.markdown(
                f'<div class="transcript-line" data-start="{item["absolute_time"]}">{text}</div>',
                unsafe_allow_html=True,
            )

    # st.divider()
    # st.subheader("📜 Transcrição")

    # st.text_area("Resultado", txt_output, height=400)

    st.divider()

    st.subheader("⬇ Exportar transcrição")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.download_button(
            "📄 TXT", txt_output, file_name="transcricao.txt", use_container_width=True
        )

    with col2:
        st.download_button(
            "📝 Markdown", md_output, file_name="transcricao.md", use_container_width=True
        )

    with col3:
        st.download_button(
            "🧾 JSON", json_output, file_name="transcricao.json", use_container_width=True
        )

# JS scroll
html(
    f"""
<script>

const container = window.parent.document.querySelector('[data-testid="stMain"]');

const target = window.parent.document.getElementById("{st.session_state.target}");

if(container && target) {{

    const rect = target.getBoundingClientRect();

    const offset = rect.top + container.scrollTop - 120;

    container.scrollTo({{
        top: offset,
        behavior: "smooth"
    }});

}}

console.log("scroll event", {st.session_state.scroll_event});

</script>
""",
    height=0,
)

html(
    f"""
<script>

window.scrollEvent = {st.session_state.scroll_event};

const parentDoc = window.parent.document
const audio = parentDoc.querySelector("audio")

if(audio){{

    const container = parentDoc.querySelector('[data-testid="stMain"]')
    const player = audio.parentElement

    const playerWidth = player.offsetWidth
    const initialTop = player.getBoundingClientRect().top + container.scrollTop

    console.log("sticky init", window.scrollEvent)

    container.addEventListener("scroll", () => {{

        if(container.scrollTop > initialTop - 20){{

            player.style.position = "fixed"
            player.style.top = "60px"
            player.style.zIndex = "9998"
            player.style.background = "white"
            player.style.padding = "8px"
            player.style.borderRadius = "8px"
            player.style.boxShadow = "0 2px 6px rgba(0,0,0,0.15)"
            player.style.width = playerWidth + "px"

        }} else {{

            player.style.position = "relative"
            player.style.top = "auto"
            player.style.boxShadow = "none"

        }}

    }})

}}

</script>
""",
    height=0,
)

html(
    f"""
<script>

window.scrollEvent = {st.session_state.scroll_event};

const parentDoc = window.parent.document
const audio = parentDoc.querySelector("audio")

if(audio){{

    const container = parentDoc.querySelector('[data-testid="stMain"]')
    const lines = parentDoc.querySelectorAll(".transcript-line")

    let lastActive = null

    audio.addEventListener("timeupdate", () => {{

        const t = audio.currentTime
        let current = null

        lines.forEach(line => {{

            const start = parseFloat(line.dataset.start)

            if(t >= start){{
                current = line
            }}

            line.classList.remove("transcript-active")

        }})

        if(current){{

            current.classList.add("transcript-active")

            if(current !== lastActive){{

                const rect = current.getBoundingClientRect()
                const viewHeight = window.innerHeight

                if(rect.top < 120 || rect.bottom > viewHeight - 120){{

                    current.scrollIntoView({{
                        behavior: "smooth",
                        block: "center"
                    }})

                }}

                lastActive = current
            }}

        }}

    }})

}}

</script>
""",
    height=0,
)
