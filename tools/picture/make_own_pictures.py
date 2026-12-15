#!/usr/bin/env python3
"""
Create a random own picture for the ESP32-eInk-Dashboard.

Reads JPG/JPEG images from pictures/own/ and uses the exact same image
processing as tools/picture/make_picture.py.

Usage (from repository root):
    python3 tools/picture/make_own_picture.py OUT_DIR

Optional:
    python3 tools/picture/make_own_picture.py OUT_DIR --seed 1234

Writes:
    OUT_DIR/own-picture.bin        800 x 452, 1 bit, 45,200 bytes
    OUT_DIR/own-picture-split.bin  400 x 452, 1 bit, 22,600 bytes

Bit format is identical to make_picture.py:
row-major, 1 bit per pixel, MSB first, 1 = black.
"""

import argparse
import os
import random
import sys

from PIL import Image, ImageOps

WIDTH, HEIGHT = 800, 452
SPLIT_WIDTH, SPLIT_HEIGHT = 400, 452

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OWN_DIR = os.path.join(REPO, "pictures", "own")

OWN_EXT = (".jpg", ".jpeg")
PAPER = 205


def to_epaper(img, width=WIDTH, height=HEIGHT, crop=False):
    """Keep image processing byte-for-byte compatible with make_picture.py."""
    img = ImageOps.exif_transpose(img).convert("L")

    if crop:
        img = ImageOps.fit(
            img,
            (width, height),
            method=Image.Resampling.LANCZOS
        )
    else:
        img.thumbnail((width, height), Image.Resampling.LANCZOS)

    img = ImageOps.autocontrast(img, cutoff=1)
    img = img.point(lambda v: 255 if v >= PAPER else v * 255 // PAPER)

    page = Image.new("L", (width, height), 255)
    page.paste(
        img,
        ((width - img.width) // 2, (height - img.height) // 2)
    )

    bw = page.convert("1")
    return bytes(b ^ 0xFF for b in bw.tobytes())


def own_pictures(folder):
    """Return JPG/JPEG files in stable order."""
    if not os.path.isdir(folder):
        return []
    return sorted(
        f for f in os.listdir(folder)
        if f.lower().endswith(OWN_EXT)
        and os.path.isfile(os.path.join(folder, f))
    )


def make(out_dir, seed=None):
    files = own_pictures(OWN_DIR)
    if not files:
        raise SystemExit("No JPG/JPEG pictures found in %s" % OWN_DIR)

    # No date-based seed: each run may choose any image, including the last one.
    chooser = random.Random(seed)
    name = chooser.choice(files)
    source_path = os.path.join(OWN_DIR, name)

    print("Selected own picture: %s" % name)

    with Image.open(source_path) as source:
        # Fullscreen image, same output as the existing PoD pipeline.
        fullscreen_data = to_epaper(source, WIDTH, HEIGHT)

        # Right-hand picture-layout area.
        split_data = to_epaper(
            source,
            SPLIT_WIDTH,