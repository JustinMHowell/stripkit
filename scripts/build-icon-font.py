#!/usr/bin/env python3
"""Build src/StripKit/Assets/Fonts/StripKitIcons.ttf: the bundled icon font used off-Windows.

On Windows the UI uses the system icon font (Segoe Fluent Icons / Segoe MDL2 Assets), which can't be
redistributed. This script draws StripKit's own line icons at the SAME private-use code points, so the
views need no per-platform glyph mapping. Standard library only; run:  python3 scripts/build-icon-font.py
"""
import math
import struct
from pathlib import Path

EM = 1000
STROKE = 64
FAMILY = "StripKit Icons"
OUT = Path(__file__).resolve().parent.parent / "src" / "StripKit" / "Assets" / "Fonts" / "StripKitIcons.ttf"


# ---- geometry: every icon is a set of stroked polylines, emitted as overlapping clockwise polygons ----
def clockwise(poly):
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    return poly[::-1] if area > 0 else poly  # y-up: positive area is counter-clockwise


def dot(p, r=STROKE / 2, n=12):
    return [(p[0] + r * math.cos(2 * math.pi * i / n), p[1] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def stroke(points, closed=False):
    pts = list(points)
    segs = list(zip(pts, pts[1:] + (pts[:1] if closed else [])))
    if not closed:
        segs = segs[: len(pts) - 1]
    polys = []
    for (x0, y0), (x1, y1) in segs:
        length = math.hypot(x1 - x0, y1 - y0)
        if length == 0:
            continue
        nx, ny = -(y1 - y0) / length * STROKE / 2, (x1 - x0) / length * STROKE / 2
        polys.append([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])
    polys += [dot(p) for p in pts]  # round joins and caps
    return polys


def arc(cx, cy, r, a0, a1, steps=40):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def refresh():
    ring = arc(500, 500, 340, 45, 345)
    px, py = ring[0]
    return stroke(ring) + stroke([(px - 210, py), (px, py), (px, py + 210)])


ICONS = {
    0xE72C: refresh(),                                                                   # Refresh
    0xE74A: stroke([(500, 120), (500, 880)]) + stroke([(200, 580), (500, 880), (800, 580)]),   # Up
    0xE74B: stroke([(500, 880), (500, 120)]) + stroke([(200, 420), (500, 120), (800, 420)]),   # Down
    0xE74D: (stroke([(150, 760), (850, 760)]) + stroke([(380, 760), (380, 880), (620, 880), (620, 760)])
             + stroke([(240, 760), (290, 100), (710, 100), (760, 760)])
             + stroke([(420, 250), (420, 620)]) + stroke([(580, 250), (580, 620)])),      # Delete
    0xE74E: (stroke([(120, 120), (120, 880), (700, 880), (880, 700), (880, 120)], closed=True)
             + stroke([(300, 880), (300, 640), (660, 640), (660, 880)])
             + stroke([(280, 120), (280, 440), (720, 440), (720, 120)])),                 # Save
    0xE768: stroke([(250, 120), (250, 880), (850, 500)], closed=True),                    # Play
    0xE769: stroke([(330, 140), (330, 860)]) + stroke([(670, 140), (670, 860)]),          # Pause
    0xE892: stroke([(200, 140), (200, 860)]) + stroke([(800, 140), (800, 860), (330, 500)], closed=True),  # Previous
    0xE893: stroke([(800, 140), (800, 860)]) + stroke([(200, 140), (200, 860), (670, 500)], closed=True),  # Next
    0xE8B5: (stroke([(500, 900), (500, 330)]) + stroke([(290, 540), (500, 330), (710, 540)])
             + stroke([(120, 420), (120, 120), (880, 120), (880, 420)])),                 # Import
    0xE8E5: stroke([(100, 160), (100, 840), (400, 840), (480, 740), (900, 740), (900, 160)], closed=True),  # OpenFile
}


# ---- TrueType writer ----
def glyph_bytes(polys):
    if not polys:
        return b"", (0, 0, 0, 0), 0, 0
    contours = [[(round(x), round(y)) for x, y in clockwise(p)] for p in polys]
    pts = [p for c in contours for p in c]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    box = (min(xs), min(ys), max(xs), max(ys))
    ends, n = [], 0
    for c in contours:
        n += len(c)
        ends.append(n - 1)
    data = struct.pack(">hhhhh", len(contours), *box)
    data += struct.pack(f">{len(ends)}H", *ends) + struct.pack(">H", 0)
    data += bytes([0x01] * len(pts))  # on-curve, 16-bit x and y deltas
    for axis in (0, 1):
        prev = 0
        for p in pts:
            data += struct.pack(">h", p[axis] - prev)
            prev = p[axis]
    data += b"\0" * (-len(data) % 4)
    return data, box, len(pts), len(contours)


def checksum(data):
    data += b"\0" * (-len(data) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def build():
    codes = sorted(ICONS)
    glyphs = [glyph_bytes([[(100, 0), (100, 700), (600, 700), (600, 0)]])] + [glyph_bytes(ICONS[c]) for c in codes]
    count = len(glyphs)

    glyf, loca = b"", [0]
    for data, *_ in glyphs:
        glyf += data
        loca.append(len(glyf))
    boxes = [g[1] for g in glyphs]
    xmin, ymin = min(b[0] for b in boxes), min(b[1] for b in boxes)
    xmax, ymax = max(b[2] for b in boxes), max(b[3] for b in boxes)

    head = struct.pack(">IIIIHHqqhhhhHHhhh", 0x00010000, 0x00010000, 0, 0x5F0F3CF5, 0x000B, EM, 0, 0,
                       xmin, ymin, xmax, ymax, 0, 8, 2, 1, 0)
    hhea = struct.pack(">IhhhHhhhhhhhhhhhH", 0x00010000, EM, 0, 0, EM, xmin, min(EM - b[2] for b in boxes), xmax,
                       1, 0, 0, 0, 0, 0, 0, 0, count)
    maxp = struct.pack(">IHHHHHHHHHHHHHH", 0x00010000, count, max(g[2] for g in glyphs), max(g[3] for g in glyphs),
                       0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0)
    hmtx = b"".join(struct.pack(">Hh", EM, b[0]) for b in boxes)

    # cmap format 4: one segment per code point, plus the mandatory 0xFFFF terminator.
    segs = [(c, c, (i + 1 - c) & 0xFFFF) for i, c in enumerate(codes)] + [(0xFFFF, 0xFFFF, 1)]
    n = len(segs)
    search = 2 * (1 << (n.bit_length() - 1))
    sub = struct.pack(">HHHHHHH", 4, 16 + 8 * n, 0, 2 * n, search, n.bit_length() - 1, 2 * n - search)
    sub += struct.pack(f">{n}H", *[s[1] for s in segs]) + struct.pack(">H", 0)
    sub += struct.pack(f">{n}H", *[s[0] for s in segs])
    sub += struct.pack(f">{n}H", *[s[2] for s in segs])
    sub += struct.pack(f">{n}H", *([0] * n))
    cmap = struct.pack(">HHHHIHHI", 0, 2, 0, 3, 20, 3, 1, 20) + sub

    names = {1: FAMILY, 2: "Regular", 3: FAMILY + " 1.0", 4: FAMILY, 5: "Version 1.0", 6: FAMILY.replace(" ", "")}
    records, strings = b"", b""
    for platform, encoding, language, codec in ((1, 0, 0, "mac_roman"), (3, 1, 0x409, "utf-16-be")):
        for name_id, text in names.items():
            raw = text.encode(codec)
            records += struct.pack(">HHHHHH", platform, encoding, language, name_id, len(raw), len(strings))
            strings += raw
    name = struct.pack(">HHH", 0, 2 * len(names), 6 + 12 * 2 * len(names)) + records + strings

    os2 = struct.pack(">HhHHHhhhhhhhhhhh", 4, EM, 400, 5, 0, 650, 600, 0, 75, 650, 600, 0, 350, 50, 300, 0)
    os2 += bytes(10) + struct.pack(">IIII", 0, 1 << 28, 0, 0) + b"STRK"  # unicode range bit 60: Private Use Area
    os2 += struct.pack(">HHHhhhHHIIhhHHH", 0x40, codes[0], codes[-1], EM, 0, 0, EM, 0, 1, 0, 500, 700, 0, 32, 1)
    post = struct.pack(">IIhhIIIII", 0x00030000, 0, -100, 50, 1, 0, 0, 0, 0)

    tables = {b"OS/2": os2, b"cmap": cmap, b"glyf": glyf, b"head": head, b"hhea": hhea, b"hmtx": hmtx,
              b"loca": struct.pack(f">{len(loca)}I", *loca), b"maxp": maxp, b"name": name, b"post": post}
    num = len(tables)
    power = 1 << (num.bit_length() - 1)
    font = struct.pack(">IHHHH", 0x00010000, num, power * 16, num.bit_length() - 1, num * 16 - power * 16)
    offset, directory, body = 12 + 16 * num, b"", b""
    for tag in sorted(tables):
        data = tables[tag]
        directory += struct.pack(">4sIII", tag, checksum(data), offset + len(body), len(data))
        body += data + b"\0" * (-len(data) % 4)
    font += directory + body
    adjust = (0xB1B0AFBA - checksum(font)) & 0xFFFFFFFF
    at = font.index(head[:8]) + 8  # head.checkSumAdjustment
    font = font[:at] + struct.pack(">I", adjust) + font[at + 4:]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(font)
    print(f"wrote {OUT} ({len(font)} bytes, {count - 1} icons)")


if __name__ == "__main__":
    build()
