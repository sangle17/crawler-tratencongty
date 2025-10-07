import io
import os
import re
import base64
from typing import Optional

import requests
from PIL import Image
import google.generativeai as genai


def _load_image_from_url(image_url: str) -> Image.Image:
    resp = requests.get(image_url, timeout=30)
    resp.raise_for_status()
    return Image.open(io.BytesIO(resp.content)).convert("RGB")


def _load_image_from_data_url(data_url: str) -> Image.Image:
    # data:[<mediatype>][;base64],<data>
    try:
        header, b64_data = data_url.split(",", 1)
    except ValueError:
        raise ValueError("Invalid data URL format")
    if ";base64" not in header:
        # Some data URLs may be urlencoded; try bytes directly
        raw = b64_data.encode("utf-8")
        return Image.open(io.BytesIO(raw)).convert("RGB")
    raw = base64.b64decode(b64_data)
    return Image.open(io.BytesIO(raw)).convert("RGB")


def _load_image_generic(source: str) -> Image.Image:
    source = source.strip()
    if source.startswith("data:image/"):
        return _load_image_from_data_url(source)
    if source.startswith("http://") or source.startswith("https://"):
        return _load_image_from_url(source)
    if os.path.isfile(source):
        return Image.open(source).convert("RGB")
    # Fallback assume URL
    return _load_image_from_url(source)


def extract_digits_from_image_url(image_url: str, model_name: Optional[str] = None, api_key: Optional[str] = None) -> str:
    """Extract and return the first continuous digit sequence found in the image.

    Uses Google Gemini multimodal model. Requires GEMINI_API_KEY to be set or provided.
    """
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is required")

    genai.configure(api_key=key)
    model_id = model_name or "gemini-1.5-flash"
    model = genai.GenerativeModel(model_id)

    image = _load_image_generic(image_url)

    prompt = (
        "Extract only the digits you see in this image. "
        "Return a single line with digits only, no spaces, no other text."
    )

    result = model.generate_content([prompt, image])
    text = (result.text or "").strip()

    # Keep digits only; prefer first continuous run
    match = re.search(r"\d+", text)
    if match:
        return match.group(0)
    # Fallback: strip non-digits
    digits = re.sub(r"\D+", "", text)
    return digits


