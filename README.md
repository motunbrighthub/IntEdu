# IntEdu-AI

**Your multilingual Nigerian AI learning companion.**

IntEdu-AI is a Streamlit chat app that acts as a friendly school tutor for Nigerian students. It answers in **English, Hausa, or Yoruba**, matching the language the student writes in, and uses familiar local examples (marketplace trading, farming, transport, family life). Instead of dumping full answers, it guides students with hints, simple examples, and step-by-step questions.

It runs on **N-ATLaS** (`NCAIR1/N-ATLaS`), a language model built for Nigerian languages.

**Live app:** https://intedu-of-intelligenteducation.streamlit.app/

---

## Features

- Multilingual tutoring in English, Hausa, and Yoruba
- Language auto-detection through the system prompt
- Guided, Socratic-style explanations instead of instant answers
- Nigerian cultural context in examples
- Chat history kept per session, with a "New Conversation" button
- Automatic GPU/CPU selection and precision (bf16, fp16, or fp32)
- Detailed error display for easier debugging
- Swap the model without touching code, using the `MODEL_ID` environment variable

---

## Project structure

```
IntEdu/
├── app.py            # Streamlit app (UI, model loading, generation)
├── requirements.txt  # Python dependencies
├── .env              # Local secrets (never commit this)
└── README.md
```

---

## Requirements

- Python 3.10+
- A Hugging Face account and access token (`HF_TOKEN`)
- A GPU for the N-ATLaS model (see the hardware notes below)

`requirements.txt`:

```
streamlit
torch
transformers
accelerate
python-dotenv
huggingface_hub
```

---

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your token
echo HF_TOKEN=your_huggingface_token > .env

# 4. Run
streamlit run app.py
```

### Environment variables

| Variable   | Required                | Description                                                                 |
|------------|-------------------------|-----------------------------------------------------------------------------|
| `HF_TOKEN` | For `NCAIR1/*` models   | Hugging Face access token                                                   |
| `MODEL_ID` | No                      | Model to load. Defaults to `NCAIR1/N-ATLaS`. Can also be a local folder path |

Never commit `.env` or your token. Add `.env` to `.gitignore`.

---

## Hardware notes

N-ATLaS is an ~8B-parameter model, so memory matters.

| Setup                         | Works?                                                               |
|-------------------------------|----------------------------------------------------------------------|
| Laptop CPU / low RAM          | Not practical. Loads for a very long time or fails with a `meta` tensor error |
| Colab T4 (about 15 GB VRAM)   | Tight. fp16 needs about 16 GB, so it may offload to CPU (slow). Use 4-bit instead |
| Colab L4 / A100, or a 24 GB+ GPU | Recommended                                                       |

**Test the UI on a small model first**, since it loads in seconds:

```powershell
# Windows PowerShell
$env:MODEL_ID="Qwen/Qwen2.5-0.5B-Instruct"
streamlit run app.py
```

```bash
# macOS / Linux
MODEL_ID=Qwen/Qwen2.5-0.5B-Instruct streamlit run app.py
```

---

## Running on Google Colab (GPU)

```python
!pip install -q streamlit transformers accelerate python-dotenv torch
!npm install -g localtunnel
```

```python
import os
from google.colab import userdata
os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")  # store it in Colab Secrets
```

```python
!streamlit run app.py &>/content/logs.txt &
!curl -s https://loca.lt/mytunnelpassword    # the IP printed here is the tunnel password
!npx localtunnel --port 8501
```

### Saving the weights so you don't re-download them

Colab wipes its disk on reset, so save to Google Drive:

```python
from google.colab import drive
from huggingface_hub import snapshot_download
drive.mount("/content/drive")

snapshot_download(
    repo_id="NCAIR1/N-ATLaS",
    local_dir="/content/drive/MyDrive/models/N-ATLaS",
    token=os.environ["HF_TOKEN"],
)
```

Then point the app at the saved copy:

```python
os.environ["MODEL_ID"] = "/content/drive/MyDrive/models/N-ATLaS"
```

---

## How it works

1. `load_model()` loads the tokenizer and model once (`st.cache_resource`) and picks the best dtype for the hardware.
2. The conversation lives in `st.session_state.messages`, starting with the tutor system prompt.
3. On each question, `generate_response()` sends the system prompt plus the last 10 messages through the model's native chat template.
4. Only the newly generated tokens are decoded and shown.
5. If generation fails, the full traceback is shown in the app and printed in the terminal.

### Generation settings

| Setting              | Value |
|----------------------|-------|
| `max_new_tokens`     | 400 (lower it for faster CPU tests) |
| `temperature`        | 0.3   |
| `top_p`              | 0.9   |
| `repetition_penalty` | 1.12  |

Edit these near the top and inside `generate_response()` in `app.py`.

---

## Customising the tutor

The tutor's personality, language rules, and teaching style live in `SYSTEM_PROMPT` at the top of `app.py`. Editing this is the fastest way to adjust behaviour before committing to fine-tuning.

---

## Roadmap: Ollama and fine-tuning

These steps are planned and not part of the current app.

### 1. Run the model through Ollama

Ollama runs models in GGUF format, so the Hugging Face weights must be converted first:

1. Convert the weights to GGUF with `llama.cpp`'s `convert_hf_to_gguf.py` and quantize them (for example Q4_K_M) to cut memory use.
2. Create a `Modelfile`:
   ```
   FROM ./natlas-q4_k_m.gguf
   SYSTEM """<your IntEdu-AI system prompt>"""
   PARAMETER temperature 0.3
   PARAMETER top_p 0.9
   ```
3. Build and run it:
   ```bash
   ollama create intedu-ai -f Modelfile
   ollama run intedu-ai
   ```
4. Update `app.py` to call Ollama's local API (`http://localhost:11434/api/chat`) instead of loading the model in-process.

Check that the Ollama chat template matches the model's own template, or replies may degrade.

### 2. Fine-tune with your own prompts and data

- Build a dataset of tutor conversations in English, Hausa, and Yoruba (question, guided hints, final explanation).
- Fine-tune with parameter-efficient methods (LoRA / QLoRA, using `peft` and `trl`) on a Colab GPU.
- Merge the adapter, save the weights, then convert to GGUF for Ollama or push them to the Hugging Face Hub.
- Evaluate on held-out questions in all three languages before replacing the base model.

### 3. Deploy on Streamlit Cloud

Streamlit Community Cloud has no GPU and limited RAM, so it **cannot load an 8B model inside the app**. The deployed app at https://intedu-of-intelligenteducation.streamlit.app/ should act as a front end that calls a model hosted elsewhere:

- Ollama on a GPU server or VPS, exposed over HTTPS, or
- A Hugging Face Inference Endpoint, or another hosted inference API.

Store the endpoint URL and keys in **Streamlit Cloud → App settings → Secrets**, never in the repository.

---

## Troubleshooting

| Problem | Cause / fix |
|---------|-------------|
| Blank `Error:` in the chat | Update to the latest `app.py`, which shows the exception type and full traceback |
| `Tensor.item() cannot be called on meta tensors` | Not enough memory, so weights were offloaded to disk. Use a smaller model or a bigger GPU |
| App loads forever on first run | The model (about 16 GB) is still downloading. Pre-download it with `snapshot_download` to see progress |
| `Missing HF_TOKEN` | Add `HF_TOKEN` to `.env` or your environment |
| Slow replies on CPU | Expected. Lower `max_new_tokens`, use a small model, or use a GPU |

---

## Acknowledgements

- **N-ATLaS** model by NCAIR (`NCAIR1/N-ATLaS`)
- Built with [Streamlit](https://streamlit.io), [Transformers](https://github.com/huggingface/transformers), and [PyTorch](https://pytorch.org)

## License

Add your license here (for example MIT), and check the N-ATLaS model card for its own usage terms.
