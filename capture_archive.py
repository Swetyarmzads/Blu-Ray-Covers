import json
import os
import re
from urllib.parse import urljoin
import requests

CATALOG_FILE = "catalog.json"
COVERS_DIR = "covers"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    ),
}

os.makedirs(COVERS_DIR, exist_ok=True)


def find_cover_image_url(release_url):
  if not release_url:
    return ""
  try:
    resp = requests.get(release_url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    html = resp.text
    og = re.search(
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        html,
        re.I,
    )
    if og:
      return urljoin(release_url, og.group(1))
    box = re.search(
        r'<img[^>]+src=["\']([^"\']*(?:boxshot|cover|product)[^"\']*\.(?:jpg|jpeg|png|webp))["\']',
        html,
        re.I,
    )
    if box:
      return urljoin(release_url, box.group(1))
  except Exception:
    pass
  return ""


def download_cover(edition_id, img_url, referer):
  if not img_url:
    return ""
  local_path = f"{COVERS_DIR}/{edition_id}.jpg"
  try:
    h = dict(HEADERS)
    if referer:
      h["Referer"] = referer
    r = requests.get(img_url, headers=h, timeout=15)
    r.raise_for_status()
    if not r.headers.get("Content-Type", "").startswith("image/"):
      return ""
    with open(local_path, "wb") as f:
      f.write(r.content)
    return f"./{local_path}"
  except Exception:
    return f"./{local_path}" if os.path.exists(local_path) else ""


def main():
  with open(CATALOG_FILE, "r", encoding="utf-8") as f:
    catalog = json.load(f)

  for film in catalog:
    for ed in film.get("editions", []):
      ed_id = ed["id"]
      rel_url = ed.get("releaseUrl", "")
      found_url = find_cover_image_url(rel_url) or ed.get(
          "fallbackImageUrl", ""
      )
      saved = download_cover(ed_id, found_url, rel_url)
      if saved:
        ed["coverUrl"] = saved

  with open(CATALOG_FILE, "w", encoding="utf-8") as f:
    json.dump(catalog, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
  main()
