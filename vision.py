import base64
import json
import os

import requests


def extract_record_info(image_path: str) -> dict:
    """Use Pixtral to extract artist, title, and tracks from a vinyl record photo."""
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        raise RuntimeError("MISTRAL_API_KEY not set")

    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")

    ext = os.path.splitext(image_path)[1].lower()
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
    media_type = mime.get(ext.lstrip("."), "image/jpeg")

    prompt = (
        "You are looking at a photo of a vinyl record (front or back cover, or label). "
        "Extract the following information and return ONLY valid JSON with no other text:\n"
        "{\n"
        '  "artist": "Artist Name",\n'
        '  "title": "Album Title",\n'
        '  "tracks": [\n'
        '    {"side": "A", "position": 1, "name": "Track Name"},\n'
        "    ...\n"
        "  ]\n"
        "}\n"
        "If you cannot determine a field, use null. List all tracks you can read."
    )

    response = requests.post(
        "https://api.mistral.ai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": "pixtral-large-latest",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{media_type};base64,{image_data}"},
                        },
                    ],
                }
            ],
            "max_tokens": 2000,
        },
        timeout=60,
    )
    response.raise_for_status()

    text = response.json()["choices"][0]["message"]["content"]
    # Strip markdown code fences if present
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

    return json.loads(text)
