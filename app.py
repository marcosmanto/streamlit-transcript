import json
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import streamlit as st
from faster_whisper import WhisperModel
from pydub import AudioSegment
from pydub.silence import detect_silence

st.title("🎙 WhatsApp Conversation Analyzer")

st.write("Envie vários áudios .ogg do WhatsApp e gere uma transcrição estruturada da conversa.")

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
# Processamento
# -----------------------------


def process_audio(i, file, timeline):

    with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp:
        tmp.write(file.read())
        path = tmp.name

    audio = AudioSegment.from_file(path)
    duration = len(audio) / 1000

    silences = detect_silence(audio, min_silence_len=700, silence_thresh=-45)

    segments, info = model.transcribe(
        path,
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
    )

    segments = list(segments)

    results = []

    for seg in segments:
        start = seg.start
        text = seg.text.strip()

        results.append(
            {
                "audio_index": i + 1,
                "file": file.name,
                "time": start,
                "text": text,
            }
        )

    if silences:
        silence_duration = (silences[0][1] - silences[0][0]) / 1000

        results.append(
            {
                "audio_index": i + 1,
                "file": file.name,
                "time": timeline + duration,
                "text": f"[silêncio {silence_duration:.1f}s]",
            }
        )

    return results, duration


if uploaded_files:
    if st.button("🚀 Processar conversa"):
        files_sorted = sorted(uploaded_files, key=lambda x: extract_datetime(x.name))

        progress = st.progress(0, text="Transcrevendo áudios...")

        timeline = 0

        conversation = []

        completed = 0

        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = []

            for i, file in enumerate(files_sorted):
                futures.append(executor.submit(process_audio, i, file, timeline))

            for future in as_completed(futures):
                results, duration = future.result()

                conversation.extend(results)

                timeline += duration

                completed += 1
                progress.progress(
                    completed / len(files_sorted),
                    text=f"Processando áudio {completed}/{len(files_sorted)}",
                )

        conversation = sorted(conversation, key=lambda x: (extract_datetime(x["file"]), x["time"]))

        # -----------------------------
        # Gerar outputs
        # -----------------------------

        txt_output = ""
        md_output = ""
        json_output = json.dumps(conversation, indent=2, ensure_ascii=False)

        current_audio = None
        current_day = None

        for item in conversation:
            audio_index = item["audio_index"]
            filename = item["file"]

            audio_date = extract_datetime(filename).date()

            if current_day != audio_date:
                day_header = f"\n📅 {audio_date.strftime('%d/%m/%Y')}\n"

                txt_output += day_header
                md_output += f"\n## 📅 {audio_date.strftime('%d/%m/%Y')}\n\n"

                current_day = audio_date

            if current_audio != audio_index:
                time_str = extract_time_str(filename)

                header = f"\n🎧 Áudio {audio_index} — {time_str} ({filename})\n"

                txt_output += header
                md_output += f"\n### 🎧 Áudio {audio_index} — {time_str} ({filename})\n\n"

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
