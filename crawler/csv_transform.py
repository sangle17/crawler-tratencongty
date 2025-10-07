import csv
import os
import shutil
from typing import List

from .llm_extractor import extract_digits_from_image_url


def _looks_like_image_url(value: str) -> bool:
    if not value:
        return False
    v = value.strip().lower()
    if v.startswith("data:image/"):
        return True
    if v.startswith("http://") or v.startswith("https://"):
        # Heuristic: common image extensions or any URL field
        if any(v.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")):
            return True
        return True
    if os.path.isfile(value):
        return True
    return False


def transform_csv_in_place(file_path: str, backup: bool = True, model_name: str = "gemini-1.5-flash") -> None:
    if backup:
        shutil.copyfile(file_path, f"{file_path}.bak")

    rows: List[dict]
    with open(file_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = [dict(r) for r in reader]

    for row in rows:
        for key, value in list(row.items()):
            if isinstance(value, str) and _looks_like_image_url(value):
                try:
                    digits = extract_digits_from_image_url(value, model_name=model_name)
                    if digits:
                        row[key] = digits
                except Exception:
                    # Leave value unchanged if extraction fails
                    pass

    with open(file_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


