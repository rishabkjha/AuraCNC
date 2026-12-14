#!/usr/bin/env python3
"""
img2gcode.py
Convert a black & white image into compact G-code compatible with the provided firmware.

Outputs lines <= 20 characters to match INPUT_SIZE=20 in the Arduino sketch.
Uses:
 - G28      : homing (at start)
 - G0 X.. Y.: rapid (jump) move
 - M3       : laser ON
 - G1 X.. Y.: work (cut) move
 - M5       : laser OFF

Author: ChatGPT
"""

import sys
from PIL import Image
import numpy as np
import math

# ----------------- USER PARAMETERS (tweak as needed) -----------------
MM_PER_PIXEL = 0.1       # mm per image pixel (scale). Change to fit your workspace.
INVERT = False            # If True, white = laser, black = background (invert B/W)
SERPENTINE = True         # Use alternating scan direction for each row
THRESHOLD = 128           # B/W threshold for grayscale images (0-255)
MIN_RUN_LENGTH_MM = 0.5  # skip runs shorter than this (to avoid tiny dots)
MAX_LINE_LEN = 20         # must be <= INPUT_SIZE in your firmware
DECIMAL_PLACES_START = 2  # start trying this many decimals, reduce if line too long
# Origin offsets (in mm) applied to mapped coordinates
X_OFFSET_MM = 0.0
Y_OFFSET_MM = 0.0
# Work/feed speed - optional short F value; note adding F increases line length
WORK_FEED = None  # e.g. 100  (send via "G1 ... F100" would be longer -> omitted by default)
# --------------------------------------------------------------------

def load_image(path):
    img = Image.open(path).convert("L")  # grayscale
    arr = np.array(img)
    bw = (arr < THRESHOLD) if not INVERT else (arr >= THRESHOLD)
    # bw is boolean: True indicates pixel to be engraved (laser ON)
    return bw.astype(np.uint8), img.width, img.height

def pixel_to_mm(px, py, width, height):
    # Map pixel coords (px,py) to mm coordinates.
    # By default map image origin (0,0) at top-left -> (X_OFFSET, Y_OFFSET), Y increases downward.
    # The firmware likely expects a coordinate system centered or similar; user can adjust offsets.
    x_mm = px * MM_PER_PIXEL + X_OFFSET_MM
    # invert Y so increasing Y is same orientation as math (optional); keep straightforward:
    y_mm = (height - 1 - py) * MM_PER_PIXEL + Y_OFFSET_MM
    return x_mm, y_mm

def format_coord_line(cmd, x, y, decimals):
    # produce a compact "G1 X12.3 Y45.6" or "G0 X12 Y34" etc, respecting decimals
    fmt = "{{cmd}} X{{x:.{d}f}} Y{{y:.{d}f}}".format(d=decimals)
    s = fmt.format(cmd=cmd, x=x, y=y)
    if WORK_FEED is not None and cmd == "G1":
        # try to append F (no decimals)
        s2 = s + " F{}".format(int(WORK_FEED))
        return s2 if len(s2) <= MAX_LINE_LEN else s
    return s

def shorten_line(cmd, x, y):
    # reduce decimals until the length constraint is satisfied
    decimals = DECIMAL_PLACES_START
    while decimals >= 0:
        s = format_coord_line(cmd, x, y, decimals)
        if len(s) <= MAX_LINE_LEN:
            return s
        decimals -= 1
    # as a last resort, use integer coords
    s = format_coord_line(cmd, round(x), round(y), 0)
    if len(s) <= MAX_LINE_LEN:
        return s
    # if still too long, create a minimal version without spaces (fallback)
    s = "{} X{:.0f} Y{:.0f}".format(cmd, round(x), round(y))
    if len(s) <= MAX_LINE_LEN:
        return s
    raise ValueError("Cannot format coordinate to fit {} chars: {},{}".format(MAX_LINE_LEN, x, y))

def line_for_jump(x, y):
    return shorten_line("G0", x, y)

def line_for_cut(x, y):
    return shorten_line("G1", x, y)

def generate_gcode(bw, width, height):
    lines = []
    # header: homing
    lines.append("G28")  # homing supported in firmware -> case 28
    # optionally move to 0,0
    #lines.append("G0 X0 Y0")
    # Raster scan rows
    for row in range(height):
        y = row
        if SERPENTINE and (row % 2 == 1):
            rng = range(width - 1, -1, -1)
        else:
            rng = range(0, width, 1)

        in_run = False
        run_start_px = None
        run_end_px = None

        for px in rng:
            val = bw[row, px]  # 1 => engraving
            if val and not in_run:
                in_run = True
                run_start_px = px
                run_end_px = px
            elif val and in_run:
                run_end_px = px
            elif not val and in_run:
                # end the run
                # map start and end to mm
                sx_mm, sy_mm = pixel_to_mm(run_start_px, row, width, height)
                ex_mm, ey_mm = pixel_to_mm(run_end_px, row, width, height)
                # compute run length
                run_length = math.hypot(ex_mm - sx_mm, ey_mm - sy_mm)
                if run_length >= MIN_RUN_LENGTH_MM:
                    # Jump to start (G0), laser on (M3), cut to end (G1), laser off (M5)
                    try:
                        lines.append(line_for_jump(sx_mm, sy_mm))
                    except ValueError:
                        # try a fallback: jump only X or only Y minimal
                        lines.append("G0")
                    lines.append("M3")  # Laser ON
                    try:
                        lines.append(line_for_cut(ex_mm, ey_mm))
                    except ValueError:
                        lines.append("G1")
                    lines.append("M5")  # Laser OFF
                in_run = False
                run_start_px = None
                run_end_px = None
        # handle run reaching row end
        if in_run:
            sx_mm, sy_mm = pixel_to_mm(run_start_px, row, width, height)
            ex_mm, ey_mm = pixel_to_mm(run_end_px, row, width, height)
            run_length = math.hypot(ex_mm - sx_mm, ey_mm - sy_mm)
            if run_length >= MIN_RUN_LENGTH_MM:
                try:
                    lines.append(line_for_jump(sx_mm, sy_mm))
                except ValueError:
                    lines.append("G0")
                lines.append("M3")
                try:
                    lines.append(line_for_cut(ex_mm, ey_mm))
                except ValueError:
                    lines.append("G1")
                lines.append("M5")
    # final: move to home or origin
    lines.append("G28")
    return lines

def save_gcode(lines, outpath):
    with open(outpath, "w") as f:
        for l in lines:
            f.write(l + "\n")
    print(f"Wrote {len(lines)} lines to {outpath}")

def main():
    if len(sys.argv) < 3:
        print("Usage: python img2gcode.py input_image.png output.gcode")
        sys.exit(1)
    img_path = sys.argv[1]
    out_path = sys.argv[2]
    bw, w, h = load_image(img_path)
    print(f"Image loaded: {img_path} ({w} x {h}), MM_PER_PIXEL={MM_PER_PIXEL}, SERPENTINE={SERPENTINE}")
    lines = generate_gcode(bw, w, h)
    save_gcode(lines, out_path)
    print("Sample (first 40 lines):")
    for ln in lines[:40]:
        print(ln)

if __name__ == "__main__":
    main()
