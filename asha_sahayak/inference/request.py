"""Backend-agnostic preparation of a model request."""
from dataclasses import dataclass

from PIL import Image

from asha_sahayak.imaging import image_to_base64, resize_image
from asha_sahayak.prompts import build_system_prompt, build_user_prompt


@dataclass(frozen=True)
class InferenceRequest:
    """Everything a backend needs, prepared once from the raw inputs."""

    image_b64: str
    system_prompt: str
    user_prompt: str

    @classmethod
    def build(cls, image: Image.Image, symptom_text: str, language: str) -> "InferenceRequest":
        return cls(
            image_b64=image_to_base64(resize_image(image)),
            system_prompt=build_system_prompt(language),
            user_prompt=build_user_prompt(symptom_text),
        )
