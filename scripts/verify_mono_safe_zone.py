#!/usr/bin/env python3
"""Verify Android 13+ monochrome themed icon SVGs against 66dp safe-circle geometry.

Rules verified on a 1024x1024 canvas:
1. Valid XML with viewBox="0 0 1024 1024".
2. Pure #000000 closed <path> fills only (no stroke, no opacity, no background <rect>).
3. All sampled points along lines, quadratic/cubic Beziers, and W3C elliptical arcs
   lie strictly inside the Android 108dp adaptive icon 66dp safe circle:
   R_max < 312.89px from (512, 512).
"""
from __future__ import annotations

import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SAFE_RADIUS = 1024.0 * (66.0 / 108.0) / 2.0  # 312.8889 px


def sample_arc(x1: float, y1: float, rx: float, ry: float, phi_deg: float,
               large_arc: int, sweep: int, x2: float, y2: float, steps: int = 32):
    """W3C SVG F.6.5 endpoint-to-center elliptical arc parameterization."""
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    phi = math.radians(phi_deg % 360.0)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx2, dy2 = (x1 - x2) / 2.0, (y1 - y2) / 2.0
    x1p = cos_p * dx2 + sin_p * dy2
    y1p = -sin_p * dx2 + cos_p * dy2

    lam = (x1p ** 2) / (rx ** 2) + (y1p ** 2) / (ry ** 2)
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s

    num = max(0.0, (rx * ry) ** 2 - (rx * y1p) ** 2 - (ry * x1p) ** 2)
    den = (rx * y1p) ** 2 + (ry * x1p) ** 2
    coef = math.sqrt(num / den) if den > 1e-12 else 0.0
    if large_arc == sweep:
        coef = -coef
    cxp = coef * (rx * y1p) / ry
    cyp = coef * -(ry * x1p) / rx

    cx = cos_p * cxp - sin_p * cyp + (x1 + x2) / 2.0
    cy = sin_p * cxp + cos_p * cyp + (y1 + y2) / 2.0

    def vec_angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        mag = math.hypot(ux, uy) * math.hypot(vx, vy)
        ang = math.acos(max(-1.0, min(1.0, dot / mag))) if mag > 1e-12 else 0.0
        return -ang if (ux * vy - uy * vx) < 0 else ang

    vx1, vy1 = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx2, vy2 = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    theta1 = vec_angle(1.0, 0.0, vx1, vy1)
    dtheta = vec_angle(vx1, vy1, vx2, vy2)
    if not sweep and dtheta > 0:
        dtheta -= 2.0 * math.pi
    elif sweep and dtheta < 0:
        dtheta += 2.0 * math.pi

    pts = []
    for k in range(1, steps + 1):
        th = theta1 + dtheta * (k / steps)
        px = cos_p * rx * math.cos(th) - sin_p * ry * math.sin(th) + cx
        py = sin_p * rx * math.cos(th) + cos_p * ry * math.sin(th) + cy
        pts.append((px, py))
    return pts


def audit_mono_svg(svg_path: Path) -> tuple[bool, str]:
    txt = svg_path.read_text(encoding="utf-8")
    root = ET.fromstring(txt)

    if root.attrib.get("viewBox") != "0 0 1024 1024":
        return False, f"Expected viewBox='0 0 1024 1024', got {root.attrib.get('viewBox')!r}"
    if "stroke=" in txt or "opacity=" in txt:
        return False, "Monochrome SVG must not contain stroke= or opacity= attributes"

    ns = "{http://www.w3.org/2000/svg}"
    if root.findall(f".//{ns}rect"):
        return False, "Monochrome SVG must not contain background <rect> elements"

    paths = root.findall(f".//{ns}path")
    if not paths:
        return False, "No <path> elements found"

    max_r = 0.0

    def check_pt(px: float, py: float) -> None:
        nonlocal max_r
        max_r = max(max_r, math.hypot(px - 512.0, py - 512.0))

    for idx, elem in enumerate(paths, 1):
        fill = (elem.attrib.get("fill") or "").lower()
        if fill != "#000000":
            return False, f"Path #{idx} fill must be '#000000', got {fill!r}"
        d = elem.attrib.get("d", "")
        tokens = re.findall(r"[MLHVCSQAZmlhvcsqaz]|-?\d+(?:\.\d+)?", d)
        i = 0
        cmd = None
        cx = cy = sx = sy = 0.0
        while i < len(tokens):
            tk = tokens[i]
            if re.fullmatch(r"[MLHVCSQAZmlhvcsqaz]", tk):
                cmd = tk
                i += 1
                if cmd in ("Z", "z"):
                    cx, cy = sx, sy
                continue
            rel = cmd.islower() if cmd else False
            ucmd = cmd.upper() if cmd else ""
            if ucmd == "M":
                nx, ny = float(tokens[i]), float(tokens[i + 1])
                cx, cy = (cx + nx, cy + ny) if rel else (nx, ny)
                sx, sy = cx, cy
                check_pt(cx, cy)
                i += 2
                cmd = "l" if rel else "L"
            elif ucmd == "L":
                nx, ny = float(tokens[i]), float(tokens[i + 1])
                tx, ty = (cx + nx, cy + ny) if rel else (nx, ny)
                for s in range(1, 21):
                    t = s / 20.0
                    check_pt(cx + (tx - cx) * t, cy + (ty - cy) * t)
                cx, cy = tx, ty
                i += 2
            elif ucmd == "H":
                nx = float(tokens[i])
                tx = cx + nx if rel else nx
                for s in range(1, 11):
                    check_pt(cx + (tx - cx) * (s / 10.0), cy)
                cx = tx
                i += 1
            elif ucmd == "V":
                ny = float(tokens[i])
                ty = cy + ny if rel else ny
                for s in range(1, 11):
                    check_pt(cx, cy + (ty - cy) * (s / 10.0))
                cy = ty
                i += 1
            elif ucmd == "C":
                vals = [float(tokens[i + k]) for k in range(6)]
                if rel:
                    x1, y1, x2, y2, x3, y3 = cx + vals[0], cy + vals[1], cx + vals[2], cy + vals[3], cx + vals[4], cy + vals[5]
                else:
                    x1, y1, x2, y2, x3, y3 = vals
                for s in range(1, 41):
                    t = s / 40.0
                    u = 1.0 - t
                    check_pt(
                        u**3 * cx + 3 * u**2 * t * x1 + 3 * u * t**2 * x2 + t**3 * x3,
                        u**3 * cy + 3 * u**2 * t * y1 + 3 * u * t**2 * y2 + t**3 * y3,
                    )
                cx, cy = x3, y3
                i += 6
            elif ucmd == "Q":
                vals = [float(tokens[i + k]) for k in range(4)]
                if rel:
                    x1, y1, x2, y2 = cx + vals[0], cy + vals[1], cx + vals[2], cy + vals[3]
                else:
                    x1, y1, x2, y2 = vals
                for s in range(1, 31):
                    t = s / 30.0
                    u = 1.0 - t
                    check_pt(
                        u**2 * cx + 2 * u * t * x1 + t**2 * x2,
                        u**2 * cy + 2 * u * t * y1 + t**2 * y2,
                    )
                cx, cy = x2, y2
                i += 4
            elif ucmd == "A":
                rx, ry, phi = float(tokens[i]), float(tokens[i + 1]), float(tokens[i + 2])
                large_arc, sweep = int(float(tokens[i + 3])), int(float(tokens[i + 4]))
                nx, ny = float(tokens[i + 5]), float(tokens[i + 6])
                tx, ty = (cx + nx, cy + ny) if rel else (nx, ny)
                for px, py in sample_arc(cx, cy, rx, ry, phi, large_arc, sweep, tx, ty):
                    check_pt(px, py)
                cx, cy = tx, ty
                i += 7
            else:
                return False, f"Unsupported SVG command {cmd!r} in path #{idx}"

    if max_r >= SAFE_RADIUS:
        return False, f"Safe-circle breach: R_max={max_r:.2f}px >= {SAFE_RADIUS:.2f}px"
    return True, f"PASS: {svg_path.name} | paths={len(paths)} | R_max={max_r:.2f}px < {SAFE_RADIUS:.2f}px (66dp safe circle)"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python3 verify_mono_safe_zone.py <mono-icon.svg> [...]")
        return 2
    ok_all = True
    for arg in sys.argv[1:]:
        ok, msg = audit_mono_svg(Path(arg))
        print(msg)
        if not ok:
            ok_all = False
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
