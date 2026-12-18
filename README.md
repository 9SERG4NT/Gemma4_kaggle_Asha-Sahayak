<div align="center">

# 🏥 ASHA Sahayak · आशा सहायक

**An offline-first AI triage assistant for India's frontline community health workers, built on Gemma 4.**

A health worker photographs a wound or rash, describes the symptoms by text or voice, and gets
first-aid steps and a clear referral decision in their own language.

[![Live demo](https://img.shields.io/badge/🤗%20Live%20demo-Hugging%20Face%20Space-FFD21E?style=for-the-badge)](https://huggingface.co/spaces/SERG4NT/asha-sahayak)
[![Gemma 4](https://img.shields.io/badge/Model-Gemma%204-4285F4?style=for-the-badge&logo=google)](https://huggingface.co/google/gemma-4-31B-it)
[![Gradio](https://img.shields.io/badge/Gradio-5.50-FF7C00?style=for-the-badge)](https://gradio.app)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-Apache%202.0-16A34A?style=for-the-badge)](LICENSE)

*Built for the Gemma 4 Good Hackathon (Kaggle, 2026)*

</div>

<table>
  <tr>
    <td width="74%"><img src="docs/screenshots/desktop.jpg" alt="ASHA Sahayak on desktop: hero banner, sample cases and the three-step form"></td>
    <td width="26%"><img src="docs/screenshots/phone.jpg" alt="ASHA Sahayak on a phone"></td>
  </tr>
</table>

---

## Contents

- [The problem](#the-problem)
- [What it does](#what-it-does)
- [Try it](#try-it)
- [How it works](#how-it-works)
- [Run it locally](#run-it-locally)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Tests](#tests)
- [Deploying the Hugging Face Space](#deploying-the-hugging-face-space)
- [Safety and privacy](#safety-and-privacy)
- [Languages](#languages)
- [Credits and license](#credits-and-license)

---

## The problem

India has about a million ASHAs (Accredited Social Health Activists), roughly one for every
thousand villagers. They are often the only health contact a village has, and they work where:

- mobile data is weak or missing,
- the nearest doctor can be 20–50 km away,
- most workers read and speak only their regional language,
- sending patient photos to a cloud service raises legal and ethical problems under India's DPDP Act.

A worker standing next to a burn, a bite or a spreading rash needs a fast, plain answer to one
question: *can I manage this here, or must this person go to the health centre now?*

## What it does

1. **Photo**: upload a picture or take one with the camera.
2. **Symptoms** (optional): type them, or record a voice note that is transcribed on the device.
3. **Report**: Gemma 4 looks at the photo and the symptoms together and answers in the chosen
   language, in three parts:
   - **What I observe**: a hedged description, never a firm diagnosis
   - **Immediate first aid**: up to four simple steps
   - **Is urgent referral needed?**: a clear yes or no, with one sentence of reasoning

The report language can be any of **117 languages**. Seven sample cases (dog bite, burn,
chickenpox, ringworm, scabies, jaundice, cellulitis) load with one tap, each with symptoms in a
different language.

## Try it

**Hosted demo:** <https://huggingface.co/spaces/SERG4NT/asha-sahayak>

The demo runs `google/gemma-4-31B-it` through Hugging Face's inference router, which is billed
per request to the Space owner's account. If the demo says it has used up its inference credits,
run it locally instead (below); the local version is the one designed for the field anyway.

## How it works

```mermaid
flowchart LR
    photo[Photo] --> prep
    voice[Voice note] --> stt[faster-whisper<br/>on-device speech-to-text] --> text[Symptom text]
    typed[Typed symptoms] --> text
    text --> prep[Request builder<br/>resize to 1024 px, JPEG<br/>language + safety prompt]
    prep --> switch{USE_OLLAMA}
    switch -- "true (default)" --> ollama[Ollama · gemma4:e4b<br/>offline, streams tokens]
    switch -- false --> hf[HF router · gemma-4-31B-it<br/>hosted demo]
    ollama --> report[Three-part report<br/>in the chosen language]
    hf --> report
```

| Design choice | Why |
|---|---|
| One switch, two backends (`USE_OLLAMA`) | The same code runs fully offline on a village laptop with Ollama, or as a hosted demo on Hugging Face. Both backends share one contract: a generator of the accumulated text that raises `InferenceError` with a message safe to show the user. |
| Gemma 4 E4B locally | A small multimodal model that reads photos and writes in Indian scripts, small enough for consumer hardware through Ollama. |
| Gemma 4 31B for the hosted demo | The strongest Gemma 4 model offered by HF inference providers. It is served by `featherless-ai` by default; set `HF_PROVIDER` to pick another provider. |
| Language injected into the system prompt | One model serves all 117 languages, with no fine-tuning and no translation step. |
| Safety rules in the system prompt, tested statically | Hedged wording, an urgent-referral trigger list and "no drug names" are checked by fast tests that need no model. |
| Ollama over raw HTTP streaming | The report appears word by word instead of after a long wait. |
| On-device speech-to-text | Voice recordings never leave the machine. |

## Run it locally

### Offline, with Ollama (the field setup)

Prerequisites: Python 3.10+, [Ollama](https://ollama.com/download), and `ffmpeg` on the PATH for voice input.

```bash
# 1. Get the model (one-time download, about 4 GB) and keep Ollama running
ollama pull gemma4:e4b
ollama serve

# 2. Install
git clone https://github.com/9SERG4NT/Gemma4_kaggle_Asha-Sahayak.git
cd Gemma4_kaggle_Asha-Sahayak
pip install -r requirements.txt

# 3. Run, then open http://localhost:7860
python app.py
```

The header shows whether Ollama is reachable and whether the model is pulled.

### Cloud mode, with a Hugging Face token

No Ollama needed; the photo and symptoms are sent to Hugging Face's inference router.

```bash
cp .env.example .env   # then set USE_OLLAMA=false and HF_TOKEN=hf_...
python app.py
```

Your token needs the *Make calls to Inference Providers* permission, and your account needs
inference credits.

### Camera on other devices (HTTPS)

Browsers only allow the camera on `https://` or `http://localhost`. To use a phone on the same
network as the camera, put a self-signed certificate next to `app.py` and the app serves HTTPS
automatically (both files are git-ignored):

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj "/CN=localhost" -keyout key.pem -out cert.pem
```

## Configuration

Set these as environment variables or in a `.env` file (see [.env.example](.env.example)).

| Variable | Default | Purpose |
|---|---|---|
| `USE_OLLAMA` | `true` | `true`: local Ollama. `false`: Hugging Face inference router. |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server address |
| `OLLAMA_MODEL` | `gemma4:e4b` | Ollama model tag |
| `HF_TOKEN` | *(empty)* | Required when `USE_OLLAMA=false` |
| `HF_MODEL_ID` | `google/gemma-4-31B-it` | Model for cloud inference |
| `HF_PROVIDER` | `featherless-ai` | Inference provider; `cheapest` or `fastest` let Hugging Face choose |
| `WHISPER_MODEL_SIZE` | `small` | faster-whisper model: `tiny`, `base`, `small`, `medium` |
| `GRADIO_SERVER_PORT` | `7860` | Local port |
| `GRADIO_SHARE` | `false` | `true` creates a temporary public Gradio link |

Tuning constants (Ollama context size and output cap, image size, timeouts) live in
[`asha_sahayak/config.py`](asha_sahayak/config.py).

## Project structure

```
├── app.py                      Entry point (the Space runs this); HTTPS if cert.pem/key.pem exist
├── asha_sahayak/
│   ├── config.py               Settings from the environment, plus tuning constants
│   ├── languages.py            117 languages: native name, Whisper code, region
│   ├── prompts.py              System and user prompts, with the safety rules
│   ├── imaging.py              Resize and JPEG/base64 encoding
│   ├── speech.py               faster-whisper speech-to-text (loaded on first use)
│   ├── compat.py               gradio_client fix for boolean JSON Schemas (Python 3.13)
│   ├── logging_setup.py
│   ├── inference/              One contract, two backends
│   │   ├── __init__.py         run_inference(): picks the backend from USE_OLLAMA
│   │   ├── request.py          Prepares the image and prompts once for either backend
│   │   ├── ollama.py           Local streaming backend and server status check
│   │   ├── huggingface.py      Hugging Face router backend
│   │   └── errors.py           InferenceError (its message is shown to the user)
│   └── ui/
│       ├── layout.py           build_demo(): assembles the Gradio app
│       ├── callbacks.py        Analyze, transcribe and placeholder handlers
│       ├── header.py           Hero banner markup and status chips
│       ├── content.py          Sample cases, copy, page-level CSS and JS snippets
│       └── theme.py            Gradio theme (light-green buttons)
├── assets/
│   ├── styles.css              Forest-and-mint design, phone layout
│   └── hero3d.js               three.js cross in the banner; static icon fallback offline
├── demo/sample_images/         Sample photos; sources and licenses in CREDITS.md
├── deploy/space-readme-header.yml   Hugging Face Space settings (see Deploying)
├── scripts/deploy_space.sh     Publishes main to the Space
├── notebook/asha_sahayak.ipynb Kaggle walkthrough notebook
├── tests/                      Mirrors the package: inference/, ui/, and module tests
├── requirements.txt
└── packages.txt                System packages for the Space (ffmpeg)
```

## Tests

```bash
pip install pytest

# Everything that needs no model and no network (58 tests, a few seconds)
python -m pytest -m "not integration"

# Just the prompt safety rules
python -m pytest tests/test_prompts.py

# Live smoke tests against a real model: Ollama with gemma4:e4b, or USE_OLLAMA=false with HF_TOKEN.
# They are skipped automatically when no backend is available.
python -m pytest -m integration
```

## Deploying the Hugging Face Space

The Space reads its settings (Gradio version, entry file, title) from a YAML header at the top of
`README.md`. GitHub would show that header as a table, so this repository keeps a clean README on
`main` and stores the header in [`deploy/space-readme-header.yml`](deploy/space-readme-header.yml).

[`scripts/deploy_space.sh`](scripts/deploy_space.sh) builds a `space-deploy` branch (main's files,
with the header added to the README) and pushes it to the Space. It uses git plumbing, so your
working tree and current branch are left alone.

```bash
git remote add space https://huggingface.co/spaces/SERG4NT/asha-sahayak   # once
scripts/deploy_space.sh                                                   # Git Bash on Windows
```

In the Space settings, add the secrets `USE_OLLAMA=false` and `HF_TOKEN`. Free CPU hardware is
enough, because inference runs on the provider. Free Spaces sleep after a period without visitors
and wake on the next visit.

## Safety and privacy

**What the model is told** (enforced in [`prompts.py`](asha_sahayak/prompts.py) and covered by tests):

- Never diagnose with certainty; always say what the condition *could* be.
- Always recommend urgent referral for heavy bleeding, deep or puncture wounds, signs of
  infection, difficulty breathing, altered consciousness, snake or animal bites, burns larger than
  the patient's palm, eye injuries and suspected fractures.
- Never name medicine brands; only general care such as cleaning and covering a wound.
- If the photo is unclear or shows no medical condition, say so instead of guessing.
- Answer only in the chosen language and its own script.

**Where data goes:**

- **Local mode:** the photo, voice note and report stay on the machine. Ollama and faster-whisper
  run locally. Gradio keeps uploads in its temporary folder on that machine. The log records
  image sizes, audio length and errors, never the symptoms, transcripts or reports.
- **Hosted demo:** the photo and symptom text are sent to Hugging Face's inference router and the
  provider that runs the model. Don't upload real patient photos to the public demo.

ASHA Sahayak is a triage aid for trained health workers. It is not a medical device and does not
replace a clinician.

## Languages

117 languages in 9 regional groups. 95 have a Whisper code for voice input; the other 22 use
Whisper's automatic language detection.

| Region | Count | Examples |
|---|---|---|
| South Asian | 19 | Marathi, Hindi, Bengali, Tamil, Telugu, Kannada, Gujarati, Malayalam, Punjabi, Urdu |
| Southeast Asian | 11 | Thai, Vietnamese, Indonesian, Filipino, Malay, Burmese, Khmer |
| East Asian | 6 | Chinese (Simplified and Traditional), Japanese, Korean, Mongolian, Tibetan |
| European Major | 35 | English, French, Spanish, German, Russian, Turkish, Georgian, Armenian |
| Middle East & Central Asia | 12 | Arabic, Hebrew, Persian, Pashto, Uzbek, Kazakh, Azerbaijani |
| African | 17 | Swahili, Amharic, Hausa, Yoruba, Zulu, Xhosa, Somali, Wolof |
| European Regional | 9 | Welsh, Catalan, Basque, Irish, Galician, Occitan, Breton |
| Indigenous Americas | 5 | Quechua, Guaraní, Nahuatl, Haitian Creole, Aymara |
| Pacific | 3 | Māori, Hawaiian, Malagasy |

## Credits and license

- Code: [Apache License 2.0](LICENSE).
- Gemma 4 weights: [Gemma Terms of Use](https://ai.google.dev/gemma/terms).
- Sample photos: Wikimedia Commons, under their own licenses (CC0, CC BY, CC BY-SA, public
  domain); authors and sources are in [demo/sample_images/CREDITS.md](demo/sample_images/CREDITS.md).
- 3D banner: [three.js](https://threejs.org) (MIT), loaded from a CDN.

Built for the **Gemma 4 Good Hackathon** on Kaggle, entered in the Main Track and the Health &
Sciences, Digital Equity and Ollama special tracks. The full write-up is in
[KAGGLE_WRITEUP.md](KAGGLE_WRITEUP.md) and the walkthrough notebook in
[notebook/asha_sahayak.ipynb](notebook/asha_sahayak.ipynb).
