# 🎙 WhatsApp Conversation Analyzer

Aplicação em **Python + Streamlit** para transcrever e estruturar conversas de áudio do WhatsApp usando **Whisper (faster-whisper)** com suporte a **GPU CUDA**.

O app permite:

* Upload de múltiplos áudios `.ogg`
* Ordenação automática pelo horário do WhatsApp
* Transcrição com **Whisper**
* Identificação de pausas (silêncio)
* Geração de **timeline da conversa**
* Exportação em **TXT, Markdown e JSON**

---

# ✨ Exemplo de saída

```
🎧 Áudio 1 (WhatsApp Audio 2026-03-11 at 20.03.11.ogg)

[00:00] Oi Marcos, boa noite...
[00:04] Eu estava no evento...

🎧 Áudio 2 (WhatsApp Ptt 2026-03-11 at 20.04.23.ogg)

[00:30] A gente fez o contrato...
```

---

# 🧠 Tecnologias utilizadas

* Python
* Streamlit
* faster-whisper
* CTranslate2
* FFmpeg
* CUDA (opcional para aceleração GPU)

---

# ⚙️ Requisitos

* Python **3.12**
* FFmpeg instalado
* CUDA **12.x** (para uso da GPU)
* GPU NVIDIA compatível (opcional)

---

# 🚀 Instalação

Clone o repositório:

```bash
git clone <repo>
cd streamlit-transcript
```

Criar ambiente virtual com **uv**:

```bash
uv venv
```

Ativar o ambiente:

Windows:

```bash
.venv\Scripts\activate
```

Instalar dependências:

```bash
uv pip install -r requirements.txt
```

---

# 🎧 Executar o aplicativo

```bash
streamlit run app.py
```

O app abrirá em:

```
http://localhost:8501
```

---

# ⚡ Uso com GPU

Se CUDA estiver instalado, o modelo pode usar GPU automaticamente.

Exemplo de configuração:

```python
WhisperModel(
    "small",
    device="cuda",
    compute_type="float16"
)
```

Para verificar uso da GPU:

```bash
nvidia-smi
```

---

# 📂 Estrutura do projeto

```
streamlit-transcript
│
├── app.py
├── requirements.txt
├── .gitignore
├── .python-version
└── README.md
```

---

# 📤 Exportações

O app permite exportar a transcrição em:

* TXT
* Markdown
* JSON estruturado

---

# 📈 Melhorias futuras

Possíveis evoluções do projeto:

* diarização de locutores
* resumo automático da conversa
* identificação de valores e prazos mencionados
* exportação em PDF
* API REST para transcrição
* processamento em batch de pastas de áudio

---

# 📄 Licença

Uso educacional e experimental.

---

# 👨‍💻 Autor

Projeto desenvolvido para análise de conversas de áudio e geração de transcrições estruturadas.
