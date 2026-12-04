"""Download any photo listed in image-sources.txt that is not in the repo yet,
convert it to a web-sized JPG and save it in static/uploads/news/."""
import io, os, urllib.request
from PIL import Image

OUT = "static/uploads/news"
os.makedirs(OUT, exist_ok=True)
for line in open("image-sources.txt", encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    name, url = line.split(maxsplit=1)
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        continue
    try:
        data = urllib.request.urlopen(url, timeout=60).read()
        img = Image.open(io.BytesIO(data)).convert("RGB")
        img.thumbnail((1280, 1280))
        img.save(path, "JPEG", quality=82, optimize=True, progressive=True)
        print("saved", path)
    except Exception as e:
        print("could not fetch", name, e)
