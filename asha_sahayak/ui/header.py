"""Hero header HTML: title, status chips and the 3D icon slot."""
from asha_sahayak.config import HF_MODEL_ID, OLLAMA_MODEL, USE_OLLAMA
from asha_sahayak.languages import LANGUAGES

# Shown until (or instead of) the WebGL cross in assets/hero3d.js.
_HERO_FALLBACK_SVG = """
<svg width="120" height="120" viewBox="0 0 92 92" aria-hidden="true">
  <circle cx="46" cy="46" r="40" fill="none" stroke="#BBF7D0" stroke-opacity="0.5" stroke-width="1.5"/>
  <path d="M38 20h16v18h18v16H54v18H38V54H20V38h18z" fill="#86EFAC" stroke="#86EFAC"
        stroke-width="6" stroke-linejoin="round"/>
</svg>
"""


def model_label(model_id: str) -> str:
    """Readable name for an HF model id: "google/gemma-4-31B-it" → "Gemma 4 31B"."""
    name = model_id.rsplit("/", 1)[-1].removesuffix("-it")
    return "Gemma 4 " + name[len("gemma-4-"):] if name.lower().startswith("gemma-4-") else name


def make_header(backend_ok: bool, backend_msg: str) -> str:
    """Render the hero: title, status chips and the 3D icon slot."""
    dot_class = "dot-online" if backend_ok else "dot-offline"
    if USE_OLLAMA:
        backend, model_name, mode = "Ollama", OLLAMA_MODEL, "Offline-first"
    else:
        backend, model_name, mode = "Cloud", model_label(HF_MODEL_ID), "Hosted demo"
    return f"""
<div id="app-header">
  <div class="header-text">
    <span class="header-eyebrow"><span class="eyebrow-dot"></span>Gemma 4 · Community health</span>
    <div class="header-title">ASHA Sahayak</div>
    <div class="header-title-native">आशा सहायक · AI triage for frontline health workers</div>
    <div class="header-subtitle">
      Snap a photo, describe the symptoms by text or voice, and get first-aid steps and a clear
      referral decision, in the worker's own language.
    </div>
    <div id="status-bar">
      <span class="status-item"><span class="{dot_class}"></span>{backend}: <strong>{backend_msg}</strong></span>
      <span class="status-item">Model: <strong>{model_name}</strong></span>
      <span class="status-item">{len(LANGUAGES)} Languages</span>
      <span class="status-item">{mode}</span>
    </div>
  </div>
  <div id="hero3d" aria-hidden="true"><div class="hero-fallback">{_HERO_FALLBACK_SVG}</div></div>
</div>
"""
