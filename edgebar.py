"""Paper-length test: right-edge bar down a full page, 1 mm gap every 10 mm.
Count segments to see where printing stops. Usage: edgebar.py [sensor byte for 10ff1003xx]"""
import sys
from PIL import Image, ImageDraw
import pp
ROWS = 2327                                                   # one A4 sheet (official app value)
im = Image.new("L", (pp.WIDTH, ROWS), 255); d = ImageDraw.Draw(im)
for y in range(0, ROWS, 10 * pp.DOTS_PER_MM):
    d.rectangle([pp.WIDTH - 12, y + 8, pp.WIDTH - 1, y + 10 * pp.DOTS_PER_MM - 1], fill=0)
pp.connect(); pp.reset()
if len(sys.argv) > 1:
    pp.send(bytes.fromhex("10ff1003" + sys.argv[1]))
pp.print_image(im)
print("sent")
