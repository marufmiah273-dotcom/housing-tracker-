"""Checks and cleans repair photos before they are saved (Member 3).

This module only uses Pillow (no Django), so it is easy to test on its own.
The form in forms.py calls clean_image() and turns any UnsafeImage error into
a normal form error message.

What happens to every upload:
1. The size in bytes is checked (maximum 5 MB).
2. Pillow reads the real file content. The file extension and the browser's
   content type are NOT trusted, because both can be faked.
3. Only real JPEG, PNG and WebP images are accepted.
4. Very large pixel dimensions are refused ("decompression bomb" protection).
5. The image is decoded and saved again as a new file. This removes hidden
   metadata such as the GPS location a phone camera adds, and anything that
   is not image data (for example a script appended to the end of the file).
6. The file gets a new random name, so a user's file name is never stored.
"""
import uuid
from io import BytesIO

from PIL import Image, ImageOps

MAX_PHOTO_BYTES = 5 * 1024 * 1024        # 5 MB
MAX_PHOTO_PIXELS = 25_000_000            # e.g. 5000 x 5000

# Pillow format name -> (file extension, content type)
ALLOWED_FORMATS = {
    'JPEG': ('jpg', 'image/jpeg'),
    'PNG': ('png', 'image/png'),
    'WEBP': ('webp', 'image/webp'),
}


class UnsafeImage(ValueError):
    """The upload is not an acceptable image. The message is shown to the user."""


def clean_image(fileobj, size=None):
    """Validate an uploaded image and return (new_bytes, new_name, content_type).

    `fileobj` is any readable binary file object. Raises UnsafeImage.
    """
    if size is None:
        fileobj.seek(0, 2)
        size = fileobj.tell()
    if size > MAX_PHOTO_BYTES:
        raise UnsafeImage('Image must be 5 MB or smaller.')

    # Step 1: identify and verify the real file content.
    try:
        fileobj.seek(0)
        with Image.open(fileobj) as probe:
            image_format = probe.format
            width, height = probe.size
            probe.verify()          # checks the file structure is not broken
    except Image.DecompressionBombError as exc:
        raise UnsafeImage('Image dimensions are too large.') from exc
    except Exception as exc:
        raise UnsafeImage('The uploaded file is not a valid image.') from exc

    if image_format not in ALLOWED_FORMATS:
        raise UnsafeImage('Upload a JPG, PNG or WebP image.')
    if width * height > MAX_PHOTO_PIXELS:
        raise UnsafeImage('Image dimensions are too large.')

    # Step 2: decode the pixels and write a brand-new file without metadata.
    # (verify() leaves the image unusable, so the file is opened again.)
    try:
        fileobj.seek(0)
        with Image.open(fileobj) as original:
            original.load()
            image = ImageOps.exif_transpose(original)  # keep photos the right way up
            transparency = image.info.get('transparency')
            image.info = {}                             # drop EXIF/GPS, text chunks, etc.
            if image_format == 'JPEG' and image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
            options = {'format': image_format, 'exif': b''}
            if image_format == 'JPEG':
                options['quality'] = 90
            if transparency is not None and image_format == 'PNG':
                options['transparency'] = transparency
            output = BytesIO()
            image.save(output, **options)
    except Exception as exc:
        raise UnsafeImage('The uploaded file is not a valid image.') from exc

    extension, content_type = ALLOWED_FORMATS[image_format]
    new_name = f'{uuid.uuid4().hex}.{extension}'
    return output.getvalue(), new_name, content_type
