"""Standalone checks for repairs/image_safety.py (no Django needed).

Run from the project folder:  python tools/check_image_safety.py repairs
"""
import sys
from io import BytesIO
sys.path.insert(0, sys.argv[1])
from PIL import Image
from PIL.TiffImagePlugin import IFDRational
import image_safety as s

results = []
def check(name, cond):
    results.append((name, bool(cond)))

def img_bytes(fmt, size=(4, 4), mode='RGB', **kw):
    b = BytesIO(); Image.new(mode, size, 'red').save(b, format=fmt, **kw); return b.getvalue()

def expect_reject(name, data, msg_part):
    try:
        s.clean_image(BytesIO(data))
    except s.UnsafeImage as e:
        check(name, msg_part in str(e)); return
    check(name, False)

# accepted formats
for fmt, ext in (('JPEG', 'jpg'), ('PNG', 'png'), ('WEBP', 'webp')):
    data, name, ctype = s.clean_image(BytesIO(img_bytes(fmt)))
    check(f'{fmt} accepted, renamed .{ext}', name.endswith('.' + ext) and len(name) == 32 + 1 + len(ext))
    check(f'{fmt} output re-opens as {fmt}', Image.open(BytesIO(data)).format == fmt)

# GPS EXIF stripped from JPEG
exif = Image.Exif(); exif[0x8825] = {2: (IFDRational(51), IFDRational(30), IFDRational(0))}; exif[0x010F] = 'PhoneMaker'
src = img_bytes('JPEG', exif=exif.tobytes())
check('source JPEG really has EXIF', b'PhoneMaker' in src)
out, _, _ = s.clean_image(BytesIO(src))
check('EXIF/GPS removed from JPEG', b'PhoneMaker' not in out and not Image.open(BytesIO(out)).getexif())

# PNG text chunk + appended script removed
from PIL.PngImagePlugin import PngInfo
info = PngInfo(); info.add_text('Comment', 'secret-location')
png = img_bytes('PNG', pnginfo=info) + b'<script>alert(1)</script>'
out, _, _ = s.clean_image(BytesIO(png))
check('PNG text chunk and appended script removed', b'secret-location' not in out and b'<script>' not in out)

# transparency kept
pal = Image.new('P', (4, 4), 0); b = BytesIO(); pal.save(b, format='PNG', transparency=0)
out, _, _ = s.clean_image(BytesIO(b.getvalue()))
check('PNG transparency kept', 'transparency' in Image.open(BytesIO(out)).info)

# CMYK / RGBA JPEG-ish conversions
data, _, _ = s.clean_image(BytesIO(img_bytes('JPEG', mode='CMYK')))
check('CMYK JPEG converted to RGB', Image.open(BytesIO(data)).mode == 'RGB')

# rejections
expect_reject('GIF disguised as .png rejected', img_bytes('GIF'), 'JPG, PNG or WebP')
expect_reject('BMP rejected', img_bytes('BMP'), 'JPG, PNG or WebP')
expect_reject('plain text rejected', b'not really an image', 'not a valid image')
expect_reject('HTML/script rejected', b'<html><script>alert(1)</script></html>', 'not a valid image')
expect_reject('PHP webshell rejected', b'<?php system($_GET["c"]); ?>', 'not a valid image')
expect_reject('Windows EXE header rejected', b'MZ\x90\x00' + b'\x00' * 200, 'not a valid image')
expect_reject('SVG rejected', b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>', 'not a valid image')
expect_reject('truncated PNG rejected', img_bytes('PNG', size=(64, 64))[:60], 'not a valid image')
expect_reject('over 5 MB rejected', img_bytes('PNG') + b'0' * (5 * 1024 * 1024 + 1), '5 MB')
expect_reject('6000x6000 pixels rejected', img_bytes('PNG', size=(6000, 6000), mode='L'), 'too large')
try:
    s.clean_image(BytesIO(img_bytes('JPEG')), size=s.MAX_PHOTO_BYTES); check('exactly 5 MB size accepted', True)
except s.UnsafeImage:
    check('exactly 5 MB size accepted', False)

ok = sum(r for _, r in results)
for name, r in results:
    print(('PASS ' if r else 'FAIL ') + name)
print(f'{ok}/{len(results)} passed')
sys.exit(0 if ok == len(results) else 1)
