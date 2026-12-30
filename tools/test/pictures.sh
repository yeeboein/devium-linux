#!/bin/bash
# Prints small copies of /tmp/shots/*.png in the log, as text (used with "bash pictures.sh"; needs Pillow).
python3 -c 'import base64, glob, io, os
from PIL import Image
for f in sorted(glob.glob("/tmp/shots/*.png")):
    im = Image.open(f).convert("RGB"); im.thumbnail((960, 960)); b = io.BytesIO(); im.save(b, "JPEG", quality=78)
    print("@@", os.path.basename(f)[:-4]); print(base64.b64encode(b.getvalue()).decode())'
