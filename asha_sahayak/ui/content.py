"""Static copy and data for the UI: sample cases, placeholder text, page head, scroll helper."""
from asha_sahayak.config import PROJECT_ROOT, USE_OLLAMA

_SAMPLES = PROJECT_ROOT / "demo" / "sample_images"

# (image, symptom text, dropdown choice). Symptom text may be in any language.
# Absolute paths, so the app also starts from another working directory.
# Image credits: demo/sample_images/CREDITS.md
EXAMPLES = [
    [str(_SAMPLES / "dog_bite.jpg"),
     "कुत्र्याने हातावर चावा घेतला, जखमेतून थोडे रक्त येत आहे.",
     "Marathi (मराठी)"],
    [str(_SAMPLES / "burn_blister.jpg"),
     "गरम तेल से हाथ जल गया, बड़ा छाला बन गया है।",
     "Hindi (हिन्दी)"],
    [str(_SAMPLES / "chickenpox.jpg"),
     "৫ বছরের শিশু, দুই দিন ধরে জ্বর আর পেটে চুলকানিযুক্ত ফুসকুড়ি।",
     "Bengali (বাংলা)"],
    [str(_SAMPLES / "ringworm.jpg"),
     "கையில் வட்ட வடிவ அரிப்பு தடிப்பு, இரண்டு வாரமாக பெரிதாகிறது.",
     "Tamil (தமிழ்)"],
    [str(_SAMPLES / "scabies.jpg"),
     "Itchy rash on the hand and between the fingers, worse at night. Children at home are itching too.",
     "Telugu (తెలుగు)"],
    [str(_SAMPLES / "jaundice_eyes.jpg"),
     "Eyes yellow for 5 days, dark urine, no appetite, feels weak.",
     "Gujarati (ગુજરાતી)"],
    [str(_SAMPLES / "cellulitis_infection.jpg"),
     "Leg is swollen, red, warm and painful since yesterday, mild fever.",
     "English (English)"],
]

OUTPUT_PLACEHOLDER = (
    "Add a photo and press Analyze.\n\n"
    "The report appears here in the selected language, in three parts:\n"
    "  • What I observe\n"
    "  • Immediate first aid\n"
    "  • Is urgent referral needed?"
)

_PRIVACY_NOTE = (
    "Running locally via Ollama: no patient data leaves this device."
    if USE_OLLAMA else
    "This hosted demo sends the photo and symptoms to a cloud model: do not upload real patient photos."
)

DISCLAIMER_HTML = f"""
<div id="disclaimer">
  <strong>Triage aid only.</strong> ASHA Sahayak does not replace a medical diagnosis. Refer serious
  or uncertain cases to a trained provider or the nearest health centre. {_PRIVACY_NOTE}
</div>
"""


# Inserted into <head> unmodified. Gradio scopes the `css=` stylesheet to its
# inner .contain box, so rules for the page shell around it must live here.
PAGE_HEAD = """
<style>
  @media (max-width: 640px) {
    gradio-app main.fillable { padding-left: 12px !important; padding-right: 12px !important; }
  }
</style>
"""

# Phones stack the columns, so after Analyze bring the report into view.
SCROLL_TO_REPORT_JS = """
() => {
  if (window.innerWidth < 960) {
    document.getElementById("report-col")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
"""
