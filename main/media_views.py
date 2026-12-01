import os
import re
import mimetypes
from django.conf import settings
from django.http import StreamingHttpResponse, Http404
from django.views.static import serve


def file_iterator(file_path, offset=0, length=None, chunk_size=8192):
    with open(file_path, 'rb') as f:
        f.seek(offset)
        remaining = length
        while True:
            bytes_length = chunk_size if remaining is None else min(remaining, chunk_size)
            data = f.read(bytes_length)
            if not data:
                break
            if remaining is not None:
                remaining -= len(data)
            yield data


def serve_media_range(request, path):
    full_path = os.path.join(settings.MEDIA_ROOT, path)
    if not os.path.exists(full_path):
        raise Http404("Файл не найден")

    range_header = request.META.get('HTTP_RANGE', '').strip()
    range_match = re.match(r'bytes=(\d+)-(\d*)', range_header)

    if not range_match:
        return serve(request, path, document_root=settings.MEDIA_ROOT)

    size = os.path.getsize(full_path)
    content_type, _ = mimetypes.guess_type(full_path)
    content_type = content_type or 'application/octet-stream'

    first_byte, last_byte = range_match.groups()
    first_byte = int(first_byte) if first_byte else 0
    last_byte = int(last_byte) if last_byte else size - 1
    if last_byte >= size:
        last_byte = size - 1
    length = last_byte - first_byte + 1

    response = StreamingHttpResponse(
        file_iterator(full_path, offset=first_byte, length=length),
        status=206,
        content_type=content_type
    )
    response['Content-Length'] = str(length)
    response['Content-Range'] = f'bytes {first_byte}-{last_byte}/{size}'
    response['Accept-Ranges'] = 'bytes'
    return response
