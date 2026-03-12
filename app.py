import json
import re
import tempfile

import streamlit as st
from faster_whisper import WhisperModel
from pydub import AudioSegment
from pydub.silence import detect_silence

st.title("🎙 WhatsApp Conversation Analyzer")

st.write(
    "Envie vários áudios .ogg do WhatsApp e gere uma transcrição estruturada da conversa."
)

# -----------------------------
# Modelo Whisper
# -----------------------------

model_size = st.selectbox(
    "Modelo de transcrição", ["tiny", "base", "small", "medium"], index=2
)


@st.cache_resource
def load_model(size):

    # device "cuda" - usa GPU (10-20× mais rápido que CPU) / float16 - usa tensor cores da RTX
    return WhisperModel(size, device="cuda", compute_type="float16")


# se aparecer "cuda" está usando a GPU
model = load_model(model_size)

print(model.model.device)

# -----------------------------
# Upload
# -----------------------------

uploaded_files = st.file_uploader(
    "Envie arquivos .ogg", type=["ogg"], accept_multiple_files=True
)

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


# -----------------------------
# Processamento
# -----------------------------

if uploaded_files:
    if st.button("🚀 Processar conversa"):
        files_sorted = sorted(uploaded_files, key=lambda x: extract_order(x.name))

        progress = st.progress(0)

        timeline = 0

        conversation = []

        for i, file in enumerate(files_sorted):
            with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp:
                tmp.write(file.read())
                path = tmp.name

            # carregar áudio
            audio = AudioSegment.from_file(path)

            duration = len(audio) / 1000

            # detectar silêncio
            silences = detect_silence(audio, min_silence_len=700, silence_thresh=-45)

            # transcrição
            segments, info = model.transcribe(
                path,
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
            )

            segments = list(segments)

            for seg in segments:
                start = timeline + seg.start
                text = seg.text.strip()

                conversation.append(
                    {
                        "audio_index": i + 1,
                        "file": file.name,
                        "time": start,
                        "text": text,
                    }
                )

            # silêncio entre áudios
            if silences:
                silence_duration = (silences[0][1] - silences[0][0]) / 1000

                conversation.append(
                    {
                        "audio_index": i + 1,
                        "file": file.name,
                        "time": timeline + duration,
                        "text": f"[silêncio {silence_duration:.1f}s]",
                    }
                )

            timeline += duration

            progress.progress((i + 1) / len(files_sorted))

        # -----------------------------
        # Gerar outputs
        # -----------------------------

        txt_output = ""
        md_output = ""
        conversation = sorted(conversation, key=lambda x: x["time"])
        json_output = json.dumps(conversation, indent=2, ensure_ascii=False)

        current_audio = None

        for item in conversation:
            audio_index = item["audio_index"]
            filename = item["file"]

            if current_audio != audio_index:
                header = f"\n🎧 Áudio {audio_index} ({filename})\n"

                txt_output += header
                md_output += f"\n### 🎧 Áudio {audio_index} ({filename})\n\n"

                current_audio = audio_index

            t = format_time(item["time"])
            text = item["text"]

            txt_output += f"[{t}] {text}\n"
            md_output += f"**[{t}]** {text}\n\n"

        st.subheader("📜 Transcrição")

        st.text_area("Resultado", txt_output, height=400)

        col1, col2, col3 = st.columns(3)

        with col1:
            st.download_button("⬇ TXT", txt_output, file_name="transcricao.txt")

        with col2:
            st.download_button("⬇ Markdown", md_output, file_name="transcricao.md")

        with col3:
            st.download_button("⬇ JSON", json_output, file_name="transcricao.json")
