"""Loading images and turning them into terminal characters (stdlib only)."""
from __future__ import annotations

import struct
import zlib

from .style import color_code

MAX_PIXELS = 25_000_000
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def load_image(path):
    """Return (width, height, rows) where rows[y][x] is (r, g, b, a)."""
    with open(path, "rb") as handle:
        data = handle.read()
    try:
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return _load_png(data)
        if data[:2] == b"P6":
            return _load_ppm(data)
    except _NeedsPillow:
        pass
    except (struct.error, zlib.error, IndexError, KeyError, ValueError) as error:
        raise ValueError(f"{path}: damaged or unsupported image ({error})") from error
    return _load_with_pillow(path)


class _NeedsPillow(Exception):
    pass


def _check_size(width, height):
    if width < 1 or height < 1 or width * height > MAX_PIXELS:
        raise ValueError(f"unusable image size {width}x{height}")


def _load_with_pillow(path):
    try:
        from PIL import Image as PILImage
    except ImportError:
        raise ValueError(
            f"{path}: this format needs Pillow. "
            'Install it with: pip install "cmdOptions[images]"') from None
    with PILImage.open(path) as source:
        _check_size(*source.size)
        image = source.convert("RGBA")
    w, h = image.size
    raw = image.tobytes()
    return w, h, [[tuple(raw[i:i + 4]) for i in range(y * w * 4, (y + 1) * w * 4, 4)]
                  for y in range(h)]


def _load_ppm(data):
    fields, position = [], 2
    while len(fields) < 3:
        while data[position:position + 1].isspace():
            position += 1
        if data[position:position + 1] == b"#":
            position = data.index(b"\n", position)
            continue
        start = position
        while position < len(data) and not data[position:position + 1].isspace():
            position += 1
        fields.append(int(data[start:position]))
    w, h, top = fields
    _check_size(w, h)
    body = data[position + 1:]
    if top != 255 or len(body) < w * h * 3:
        raise ValueError("only complete 8-bit PPM files are supported")
    return w, h, [[(*body[i:i + 3], 255) for i in range(y * w * 3, (y + 1) * w * 3, 3)]
                  for y in range(h)]


def _load_png(data):
    position, idat, palette, alpha = 8, [], b"", b""
    header = None
    while position + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[position:position + 8])
        chunk = data[position + 8:position + 8 + length]
        position += 12 + length
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"PLTE":
            palette = chunk
        elif kind == b"tRNS":
            alpha = chunk
        elif kind == b"IDAT":
            idat.append(chunk)
        elif kind == b"IEND":
            break
    if header is None:
        raise ValueError("missing PNG header")
    w, h, bits, color_type, _, _, interlace = header
    _check_size(w, h)
    if interlace:
        raise _NeedsPillow
    channels = _CHANNELS[color_type]
    stride = (w * channels * bits + 7) // 8
    step = max(channels * bits // 8, 1)
    expected = (stride + 1) * h
    raw = zlib.decompressobj().decompress(b"".join(idat), expected)
    if len(raw) < expected:
        raise ValueError("truncated PNG data")

    rows, previous = [], bytearray(stride)
    for y in range(h):
        start = y * (stride + 1)
        mode = raw[start]
        line = bytearray(raw[start + 1:start + 1 + stride])
        _unfilter(mode, line, previous, step)
        previous = line
        rows.append(_to_rgba(line, w, bits, color_type, channels, palette, alpha))
    return w, h, rows


def _unfilter(mode, line, previous, step):
    if mode == 0:
        return
    if mode not in (1, 2, 3, 4):
        raise ValueError("bad PNG filter")
    for i in range(len(line)):
        left = line[i - step] if i >= step else 0
        up = previous[i]
        if mode == 1:
            add = left
        elif mode == 2:
            add = up
        elif mode == 3:
            add = (left + up) // 2
        else:
            corner = previous[i - step] if i >= step else 0
            guess = left + up - corner
            da, db, dc = abs(guess - left), abs(guess - up), abs(guess - corner)
            add = left if da <= db and da <= dc else up if db <= dc else corner
        line[i] = (line[i] + add) & 0xFF


def _to_rgba(line, w, bits, color_type, channels, palette, alpha):
    if bits == 8:
        samples = line
    elif bits == 16:
        samples = line[::2]
    else:
        mask = (1 << bits) - 1
        samples = [(byte >> shift) & mask for byte in line
                   for shift in range(8 - bits, -1, -bits)]
    scale = 255 // ((1 << bits) - 1) if bits < 8 else 1
    # tRNS names one fully transparent gray or RGB value.
    key = None
    if alpha and color_type in (0, 2):
        key = tuple(struct.unpack(f">{channels}H", alpha[:channels * 2]))
        if bits == 16:
            key = tuple(v >> 8 for v in key)

    pixels = []
    for x in range(w):
        px = tuple(samples[x * channels:(x + 1) * channels])
        if color_type == 3:
            i = px[0]
            r, g, b = palette[i * 3:i * 3 + 3]
            pixels.append((r, g, b, alpha[i] if i < len(alpha) else 255))
        elif color_type in (0, 4):
            gray = px[0] * scale
            a = px[1] if color_type == 4 else (0 if px == key else 255)
            pixels.append((gray, gray, gray, a))
        else:
            a = px[3] if color_type == 6 else (0 if px == key else 255)
            pixels.append((px[0], px[1], px[2], a))
    return pixels


def _resize(pixels, width, height):
    """Box-filter resize, sampling at most 4x4 points per output pixel."""
    w, h, rows = pixels
    out = []
    for y in range(height):
        y0, y1 = y * h // height, max((y + 1) * h // height, y * h // height + 1)
        ys = range(y0, y1, max((y1 - y0) // 4, 1))
        row = []
        for x in range(width):
            x0, x1 = x * w // width, max((x + 1) * w // width, x * w // width + 1)
            total = [0, 0, 0, 0]
            count = 0
            for sy in ys:
                for sx in range(x0, x1, max((x1 - x0) // 4, 1)):
                    r, g, b, a = rows[sy][sx]
                    total[0] += r * a
                    total[1] += g * a
                    total[2] += b * a
                    total[3] += a
                    count += 1
            alpha = total[3]
            row.append(tuple(c // alpha for c in total[:3]) if alpha // count >= 128
                       else None)  # None = transparent
        out.append(row)
    return out


def render_image(pixels, columns, max_rows, depth):
    """Return (lines, width_in_columns), keeping the aspect ratio."""
    w, h, _ = pixels
    columns = max(columns, 1)
    height = max(round(h * columns / w), 1)  # in half-rows
    if max_rows and height > max_rows * 2:
        height = max_rows * 2
        columns = max(min(round(w * height / h), columns), 1)
    grid = _resize(pixels, columns, height)
    if len(grid) % 2:
        grid.append([None] * columns)

    lines = []
    for top, bottom in zip(grid[::2], grid[1::2]):
        cells = []
        for a, b in zip(top, bottom):
            if not depth:
                cells.append(_ascii_cell(a, b))
            elif a is None and b is None:
                cells.append(" ")
            else:
                char, fg, bg = (("\u2580", a, b) if a is not None
                                else ("\u2584", b, None))
                codes = color_code(fg, depth)
                if bg is not None:
                    codes += ";" + color_code(bg, depth, True)
                cells.append(f"\x1b[{codes}m{char}\x1b[0m")
        lines.append("".join(cells))
    return lines, columns


def _ascii_cell(a, b):
    """Brightness ramp used when color is unavailable."""
    shown = [p for p in (a, b) if p is not None]
    if not shown:
        return " "
    light = sum(0.299 * r + 0.587 * g + 0.114 * bl for r, g, bl in shown) / len(shown)
    return ".:-=+*#%@"[min(int(light / 256 * 9), 8)]
