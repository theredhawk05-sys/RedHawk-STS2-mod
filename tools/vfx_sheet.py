"""Contact sheet of out/cards/*.gif: each row = one card, 6 frames across. Usage: python vfx_sheet.py out.png Card1 Card2 ..."""
import sys, os
from PIL import Image, ImageDraw, ImageSequence
os.chdir(os.path.dirname(os.path.abspath(__file__)))
out, names = sys.argv[1], sys.argv[2:]
TW, TH, N = 210, 150, 6
sheet = Image.new("RGB", (TW * N + 110, TH * len(names)), (0, 0, 0)); d = ImageDraw.Draw(sheet)
for r, nm in enumerate(names):
    fr = [f.convert("RGB") for f in ImageSequence.Iterator(Image.open(f"out/cards/{nm}.gif"))]
    picks = [int(i * (len(fr) - 1) / (N - 1)) for i in range(N)]
    d.text((4, r * TH + 4), nm, fill=(255, 255, 255))
    for c, i in enumerate(picks):
        sheet.paste(fr[i].resize((TW, TH)), (110 + c * TW, r * TH)); d.text((112 + c * TW, r * TH + 2), str(i), fill=(255, 255, 0))
sheet.save(out)
