#!/usr/bin/env python3
"""
Portfolio PDF Generator (Samudra Jit Saha)
==========================================

Generates Landscape A4 and Portrait A4 portfolio PDFs in a separate
``pdf_portfolio/`` workspace without modifying any website source files.

Usage:
    python pdf_portfolio/generate_pdf.py
    python pdf_portfolio/generate_pdf.py --theme light
    python pdf_portfolio/generate_pdf.py --orientation landscape
    python pdf_portfolio/generate_pdf.py --quality high
    python pdf_portfolio/generate_pdf.py --include-all-more
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import shutil
import subprocess
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageOps

# --------------------------------------------------------------------------- #
# Paths & Constants
# --------------------------------------------------------------------------- #
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BUILD_DIR = SCRIPT_DIR / "build"
GIF_DIR = BUILD_DIR / "gif_frames"
NORM_DIR = BUILD_DIR / "normalized"
OPT_DIR = BUILD_DIR / "optimized"
FONTS_DIR = BUILD_DIR / "fonts"

DATA_JS = REPO_ROOT / "data.js"
INDEX_HTML = REPO_ROOT / "index.html"
COVER_SRC = REPO_ROOT / "assets" / "cover.jpg"

LOCAL_FONTS_SRC = Path(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts"))
FONT_FILES = {
    300: "Lexend-Light.ttf",
    400: "Lexend-Regular.ttf",
    500: "Lexend-Medium.ttf",
}

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

# --------------------------------------------------------------------------- #
# Theme Registry (easily switchable via --theme)
# --------------------------------------------------------------------------- #
THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg_top": "#1a1a1d",
        "bg_mid": "#141416",
        "bg_bot": "#0e0e10",
        "bg": "#151517",
        "bg_elev": "#1e1e21",
        "bg_frame": "#111113",
        "bg_frame_rgb": (17, 17, 19),
        "text": "#f0f0f0",
        "text_soft": "#aeaeb2",
        "text_faint": "#8e8e93",
        "line": "#2e2e32",
        "line_strong": "#45454a",
        "accent": "#f0f0f0",
        "badge_bg": "rgba(17, 17, 19, 0.84)",
        "badge_text": "#f0f0f0",
        "veil_top": "rgba(14, 14, 16, 0.28)",
        "veil_bot": "rgba(14, 14, 16, 0.62)",
    },
    "light": {
        "bg_top": "#f4f4f5",
        "bg_mid": "#ececef",
        "bg_bot": "#e3e3e7",
        "bg": "#f0f0f0",
        "bg_elev": "#fafafa",
        "bg_frame": "#fafafa",
        "bg_frame_rgb": (250, 250, 250),
        "text": "#1c1c1e",
        "text_soft": "#48484a",
        "text_faint": "#636366",
        "line": "#d1d1d6",
        "line_strong": "#aeaeb2",
        "accent": "#1c1c1e",
        "badge_bg": "rgba(28, 28, 30, 0.86)",
        "badge_text": "#fafafa",
        "veil_top": "rgba(0, 0, 0, 0.12)",
        "veil_bot": "rgba(0, 0, 0, 0.42)",
    },
    "slate": {
        "bg_top": "#1b1e23",
        "bg_mid": "#15181c",
        "bg_bot": "#101216",
        "bg": "#16191d",
        "bg_elev": "#20242a",
        "bg_frame": "#121518",
        "bg_frame_rgb": (18, 21, 24),
        "text": "#eef1f5",
        "text_soft": "#b0b7c2",
        "text_faint": "#858d99",
        "line": "#2f353f",
        "line_strong": "#464f5d",
        "accent": "#eef1f5",
        "badge_bg": "rgba(18, 21, 24, 0.86)",
        "badge_text": "#eef1f5",
        "veil_top": "rgba(16, 18, 22, 0.28)",
        "veil_bot": "rgba(16, 18, 22, 0.62)",
    },
}

# --------------------------------------------------------------------------- #
# PDF-Only Profile Links & Editorial Polish Overrides
# --------------------------------------------------------------------------- #
PROFILE_INFO = {
    "name": "Samudra Jit Saha",
    "tagline": "Robotics and Mechatronics Engineer",
    "email": "samudragm404@gmail.com",
    "instagram_url": "https://www.instagram.com/samudrajs/",
    "instagram_handle": "@samudrajs",
    "linkedin_url": "https://www.linkedin.com/in/samudra-jit-saha-406836277/",
    "web_url": "https://samudrajs.github.io/Portfolio-Website/",
    "year": "2026",
}

COMPANY_POLISH = {
    "BioDynamics Lab, University of Dhaka": "Bio Dynamics Lab · University of Dhaka",
    "MAIM Lab, University of Dhaka": "MAIM Lab · University of Dhaka",
    "KFUPM, Saudi Arabia": "KFUPM · Saudi Arabia",
}

ACHIEVEMENT_POLISH = {
    "1st place, Robotronics fest'26": "1st Place, Robotronics Fest 2026",
    "2nd place, Robotronics fest 2026": "2nd Place, Robotronics Fest 2026",
}

DESCRIPTION_POLISH = {
    "Hydra": (
        "Leading a team of mechanical and electrical engineers as Head of Hardware "
        "Design to accomplish the launch of portable water filter based products. "
        "Initially worked to develop the mechanical connector for the portable "
        "filter and currently developing the smart bottle with app integration for "
        "proper hydration tracking."
    ),
}

CAPTION_POLISH_BY_PROJECT = {
    "Hydra": {
        "Development of Hydra-Smart, a IoT based bottle tracking real time water level and hydration of user throughout the day": (
            "Development of Hydra-Smart, an IoT-based bottle tracking real-time water "
            "level and hydration of user throughout the day"
        ),
    },
    "Composite wrapping on Steel pipes": {
        "Steel pipe with composite wrapping withholding pressurel": (
            "Steel pipe with composite wrapping withholding pressure"
        ),
    },
    "Bat-inspired Drone Perching": {
        "The drone only assembly  We first tuned and tested the drone only for baseline": (
            "Drone-only assembly tuned and tested for baseline"
        ),
        "grasp experiment": "Grasp force and stability experiment",
        "leg after deform": "Leg structure deformation analysis after loading",
        "leg topology": "Leg topology optimization study",
        "manual perching trials": "Manual perching trials in lab",
        "perch envelope pointing": "Perching workspace envelope and pointing analysis",
        "rl iteration diagnostics": "Reinforcement learning iteration diagnostics",
        "rl perching and force": "Reinforcement learning perching trajectory and contact force",
    },
}

AND_MORE_EXCLUDE_SUBSTRINGS = (
    "10_Intricately detailed fantasy Dwarven",
    "11_Tactical semi-automatic pistol",
    "12_Isometric architectural rendering",
)

# Option B Page Split Configuration (P1 count for 2-page spreads)
SPREAD_P1_LANDSCAPE = {
    "Decipede": 5,
    "Turtlebot": 5,
    "Bat-inspired Drone Perching": 4,
    "XENO CERES": 5,
    "And more": 4,  # becomes 5 when --include-all-more is set (14 images)
}
SPREAD_P1_PORTRAIT = {
    "Decipede": 5,
    "Turtlebot": 5,
    "Bat-inspired Drone Perching": 6,
    "XENO CERES": 5,
    "And more": 4,  # becomes 5 when --include-all-more is set (14 images)
}

DIAGRAM_RE = re.compile(
    r"(schematic|plot|benchmark|trajectory|wireframe|circuit|burst|locus|cad|"
    r"topology|diagnostics|envelope|hierarchy|rendering)",
    re.I,
)


# --------------------------------------------------------------------------- #
# Data Models
# --------------------------------------------------------------------------- #
@dataclass
class MediaItem:
    index: int
    rel_src: str
    caption: str
    width: int
    height: int
    is_gif: bool

    @property
    def ratio(self) -> float:
        return self.width / max(1, self.height)


@dataclass
class ProjectData:
    slug: str
    category_name: str
    category_slug: str
    title: str
    company: str
    description: str
    skills: List[str]
    links: List[Dict[str, str]]
    achievements: List[str]
    images: List[MediaItem]
    has_gif: bool


@dataclass
class CollageTile:
    item: MediaItem
    w_mm: float
    h_mm: float


@dataclass
class CollageRow:
    tiles: List[CollageTile]
    h_mm: float
    cap_h_mm: float


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def slugify(text: str) -> str:
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", text.lower()))


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def find_browser() -> Path:
    for candidate in CHROME_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "Could not locate Chrome or Edge executable for headless PDF export."
    )


def setup_fonts() -> Dict[int, str]:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    font_rels: Dict[int, str] = {}
    for weight, fname in FONT_FILES.items():
        src = LOCAL_FONTS_SRC / fname
        if not src.is_file():
            raise FileNotFoundError(f"Expected local font not found: {src}")
        dst = FONTS_DIR / fname
        if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
        font_rels[weight] = f"fonts/{fname}"
    return font_rels


def extract_bio_from_index() -> str:
    raw_html = INDEX_HTML.read_text(encoding="utf-8")
    m = re.search(
        r'<p[^>]*class="intro__text"[^>]*id="introText"[^>]*>(.*?)</p>',
        raw_html,
        re.S,
    )
    if not m:
        raise RuntimeError("Could not find #introText in index.html")
    text = m.group(1).replace("\u200b", "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def load_portfolio_data() -> dict:
    raw = DATA_JS.read_text(encoding="utf-8")
    m = re.search(r"window\.PORTFOLIO_DATA\s*=\s*(\{.*\});", raw, re.S)
    if not m:
        raise RuntimeError("Could not parse window.PORTFOLIO_DATA in data.js")
    return json.loads(m.group(1))


def extract_gif_mid_frame(
    gif_path: Path, out_path: Path, bg_rgb: Tuple[int, int, int]
) -> Tuple[int, int]:
    """Extract the exact middle-time frame with full sequential GIF compositing."""
    with Image.open(gif_path) as im:
        n_frames = getattr(im, "n_frames", 1)
        durations: List[int] = []
        for f in range(n_frames):
            im.seek(f)
            d = im.info.get("duration", 100)
            durations.append(d if (isinstance(d, (int, float)) and d > 0) else 100)
        total_ms = sum(durations)
        half_ms = total_ms / 2.0
        acc = 0.0
        mid_idx = n_frames // 2
        for idx, d in enumerate(durations):
            acc += d
            if acc >= half_ms:
                mid_idx = idx
                break

    # Second pass: open fresh and seek sequentially 0..mid_idx so delta frames composite properly
    with Image.open(gif_path) as im2:
        for f in range(mid_idx + 1):
            im2.seek(f)
        rgba = im2.convert("RGBA")
        canvas = Image.new("RGBA", rgba.size, (*bg_rgb, 255))
        composited = Image.alpha_composite(canvas, rgba).convert("RGB")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        composited.save(out_path, format="PNG", optimize=True)
        return composited.size


def optimize_image_for_pdf(
    pil_im: Image.Image,
    out_path: Path,
    is_diagram: bool,
    quality_mode: str,
    bg_rgb: Tuple[int, int, int],
    is_cover: bool = False,
) -> Tuple[int, int]:
    """Normalize orientation, flatten transparency, resize sensibly, and save JPEG."""
    im = ImageOps.exif_transpose(pil_im)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        rgba = im.convert("RGBA")
        canvas = Image.new("RGBA", rgba.size, (*bg_rgb, 255))
        rgb = Image.alpha_composite(canvas, rgba).convert("RGB")
    elif im.mode != "RGB":
        rgb = im.convert("RGB")
    else:
        rgb = im

    if is_cover:
        max_dim = 2400 if quality_mode == "balanced" else 2800
        q = 84 if quality_mode == "balanced" else 88
        subsampling = 2
    elif is_diagram:
        max_dim = 1900 if quality_mode == "balanced" else 2200
        q = 88 if quality_mode == "balanced" else 92
        subsampling = 0
    else:
        max_dim = 1500 if quality_mode == "balanced" else 1900
        q = 82 if quality_mode == "balanced" else 88
        subsampling = 2

    w, h = rgb.size
    long_edge = max(w, h)
    if long_edge > max_dim:
        scale = max_dim / float(long_edge)
        new_size = (max(1, round(w * scale)), max(1, round(h * scale)))
        rgb = rgb.resize(new_size, Image.Resampling.LANCZOS)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb.save(
        out_path,
        format="JPEG",
        quality=q,
        optimize=True,
        subsampling=subsampling,
    )
    return rgb.size


def prepare_cover_image(quality_mode: str, bg_rgb: Tuple[int, int, int]) -> str:
    if quality_mode == "original":
        return "../../assets/cover.jpg"
    out_cover = OPT_DIR / "cover_opt.jpg"
    with Image.open(COVER_SRC) as im:
        optimize_image_for_pdf(
            im,
            out_cover,
            is_diagram=False,
            quality_mode=quality_mode,
            bg_rgb=bg_rgb,
            is_cover=True,
        )
    return f"optimized/{out_cover.name}"


def prepare_media_item(
    project_slug: str,
    idx: int,
    raw_img: dict,
    project_title: str,
    bg_rgb: Tuple[int, int, int],
    quality_mode: str = "balanced",
    is_single_proj: bool = False,
) -> MediaItem:
    rel_clean = urllib.parse.unquote(raw_img["src"].split("?")[0])
    abs_path = REPO_ROOT / rel_clean
    if not abs_path.is_file():
        raise FileNotFoundError(f"Missing media asset: {abs_path}")

    caption = raw_img.get("caption", "")
    caption = CAPTION_POLISH_BY_PROJECT.get(project_title, {}).get(caption, caption)
    is_diagram = is_single_proj or bool(
        DIAGRAM_RE.search(abs_path.name) or DIAGRAM_RE.search(caption)
    )

    if abs_path.suffix.lower() == ".gif":
        out_png = GIF_DIR / f"{project_slug}_{idx:02d}.png"
        w, h = extract_gif_mid_frame(abs_path, out_png, bg_rgb)
        if quality_mode == "original":
            rel_from_build = f"gif_frames/{out_png.name}"
        else:
            out_jpg = OPT_DIR / f"{project_slug}_{idx:02d}.jpg"
            with Image.open(out_png) as gim:
                w, h = optimize_image_for_pdf(
                    gim,
                    out_jpg,
                    is_diagram=is_diagram,
                    quality_mode=quality_mode,
                    bg_rgb=bg_rgb,
                )
            rel_from_build = f"optimized/{out_jpg.name}"
        return MediaItem(
            index=idx,
            rel_src=rel_from_build,
            caption=caption,
            width=w,
            height=h,
            is_gif=True,
        )

    with Image.open(abs_path) as im:
        if quality_mode != "original":
            out_jpg = OPT_DIR / f"{project_slug}_{idx:02d}.jpg"
            w, h = optimize_image_for_pdf(
                im,
                out_jpg,
                is_diagram=is_diagram,
                quality_mode=quality_mode,
                bg_rgb=bg_rgb,
            )
            rel_from_build = f"optimized/{out_jpg.name}"
        else:
            exif = im.getexif()
            orient = exif.get(274, 1) if exif else 1
            if orient != 1:
                fixed = ImageOps.exif_transpose(im)
                if fixed.mode != "RGB":
                    fixed = fixed.convert("RGB")
                out_jpg = NORM_DIR / f"{project_slug}_{idx:02d}.jpg"
                out_jpg.parent.mkdir(parents=True, exist_ok=True)
                fixed.save(out_jpg, format="JPEG", quality=95, subsampling=0)
                w, h = fixed.size
                rel_from_build = f"normalized/{out_jpg.name}"
            else:
                w, h = im.size
                rel_from_build = "../../" + urllib.parse.quote(
                    abs_path.relative_to(REPO_ROOT).as_posix(), safe="/"
                )

    return MediaItem(
        index=idx,
        rel_src=rel_from_build,
        caption=caption,
        width=w,
        height=h,
        is_gif=False,
    )


def prepare_projects(
    raw_data: dict,
    bg_rgb: Tuple[int, int, int],
    include_all_more: bool,
    quality_mode: str = "balanced",
) -> List[Tuple[str, str, List[ProjectData]]]:
    categories_out: List[Tuple[str, str, List[ProjectData]]] = []
    for cat in raw_data.get("categories", []):
        cat_name = cat["name"]
        cat_slug = slugify(cat_name)
        projs_out: List[ProjectData] = []
        for p in cat.get("projects", []):
            title = p["title"]
            p_slug = slugify(title)
            raw_imgs = list(p["images"])
            if title == "Turtlebot" and len(raw_imgs) >= 2:
                raw_imgs[0], raw_imgs[1] = raw_imgs[1], raw_imgs[0]
            if title == "And more" and not include_all_more:
                raw_imgs = [
                    img
                    for img in raw_imgs
                    if not any(
                        sub in urllib.parse.unquote(img["src"])
                        for sub in AND_MORE_EXCLUDE_SUBSTRINGS
                    )
                ]
            is_single = len(raw_imgs) == 1
            media_items = [
                prepare_media_item(
                    p_slug,
                    i,
                    img,
                    title,
                    bg_rgb,
                    quality_mode=quality_mode,
                    is_single_proj=is_single,
                )
                for i, img in enumerate(raw_imgs, 1)
            ]
            has_gif = any(m.is_gif for m in media_items)
            links = list(p.get("links", []))
            if has_gif:
                links.append(
                    {
                        "label": "Working Demo",
                        "url": f"{PROFILE_INFO['web_url']}#{cat_slug}",
                    }
                )
            company = COMPANY_POLISH.get(p.get("company", ""), p.get("company", ""))
            desc = DESCRIPTION_POLISH.get(title, p.get("description", ""))
            achievements = [
                ACHIEVEMENT_POLISH.get(a, a) for a in p.get("achievements", [])
            ]
            projs_out.append(
                ProjectData(
                    slug=p_slug,
                    category_name=cat_name,
                    category_slug=cat_slug,
                    title=title,
                    company=company,
                    description=desc,
                    skills=list(p.get("skills", [])),
                    links=links,
                    achievements=achievements,
                    images=media_items,
                    has_gif=has_gif,
                )
            )
        categories_out.append((cat_name, cat_slug, projs_out))
    return categories_out


# --------------------------------------------------------------------------- #
# Aspect-Ratio-Exact Justified-Row Collage Packer
# --------------------------------------------------------------------------- #
def estimate_caption_height_mm(caption: str, width_mm: float) -> float:
    """Conservative caption height estimate for 6.3pt Lexend (line-height 1.24)."""
    if not caption:
        return 0.0
    # Average glyph width of Lexend at 6.3pt is ~1.18mm; include badge + index prefix "~00  "
    text_len = len(caption) + 5
    chars_per_line = max(10.0, (width_mm - 1.5) / 1.16)
    lines = min(3, max(1, math.ceil(text_len / chars_per_line)))
    # 6.3pt * 1.24 = 7.81pt ~= 2.76mm per line + 2.0mm top/bottom buffer
    return lines * 2.85 + 2.0


def pack_collage(
    items: List[MediaItem],
    avail_w: float,
    avail_h: float,
    max_per_row: int = 4,
    gx: float = 3.0,
    gy: float = 3.0,
    hero_first_row_pref: bool = False,
    min_rows: int = 1,
) -> Tuple[List[CollageRow], float]:
    """Partition items into contiguous rows preserving order, matching exact ratios."""
    n = len(items)
    if n == 0:
        return [], 0.0

    # Generate contiguous partitions; forbid non-hero 1-item rows when n >= 4 (unless ultra-wide)
    partitions: List[List[Tuple[int, int]]] = []

    def backtrack(start: int, cur: List[Tuple[int, int]], restrict_singles: bool) -> None:
        if start == n:
            if len(cur) >= min_rows:
                partitions.append(list(cur))
            return
        upper = min(n, start + max_per_row)
        for end in range(start + 1, upper + 1):
            k = end - start
            if restrict_singles and k == 1 and n >= 4 and len(cur) > 0 and items[start].ratio < 2.8:
                continue
            cur.append((start, end))
            backtrack(end, cur, restrict_singles)
            cur.pop()

    backtrack(0, [], True)
    if not partitions:
        backtrack(0, [], False)

    best_rows: Optional[List[CollageRow]] = None
    best_total_h = 0.0
    best_score = float("inf")

    for part in partitions:
        raw_rows: List[CollageRow] = []
        for s, e in part:
            sub = items[s:e]
            k = len(sub)
            sum_r = sum(it.ratio for it in sub)
            h_row = (avail_w - (k - 1) * gx) / max(0.01, sum_r)
            tiles = [CollageTile(item=it, w_mm=h_row * it.ratio, h_mm=h_row) for it in sub]
            cap_h = max(estimate_caption_height_mm(t.item.caption, t.w_mm) for t in tiles)
            raw_rows.append(CollageRow(tiles=tiles, h_mm=h_row, cap_h_mm=cap_h))

        raw_img_h = sum(r.h_mm for r in raw_rows)
        raw_cap_gap = sum(r.cap_h_mm for r in raw_rows) + gy * max(0, len(raw_rows) - 1)
        raw_total_h = raw_img_h + raw_cap_gap

        # Uniformly scale down if raw_total_h > avail_h so every candidate fits cleanly
        if raw_total_h > avail_h:
            scale = max(0.2, (avail_h - raw_cap_gap) / max(0.1, raw_img_h))
            rows: List[CollageRow] = []
            for r in raw_rows:
                nh = r.h_mm * scale
                ntiles = [
                    CollageTile(item=t.item, w_mm=t.w_mm * scale, h_mm=nh) for t in r.tiles
                ]
                ncap = max(estimate_caption_height_mm(t.item.caption, t.w_mm) for t in ntiles)
                rows.append(CollageRow(tiles=ntiles, h_mm=nh, cap_h_mm=ncap))
            new_cap_gap = sum(r.cap_h_mm for r in rows) + gy * max(0, len(rows) - 1)
            new_img_h = sum(r.h_mm for r in rows)
            if new_img_h + new_cap_gap > avail_h:
                scale2 = max(0.2, (avail_h - new_cap_gap) / max(0.1, new_img_h))
                scale *= scale2
                rows = [
                    CollageRow(
                        tiles=[
                            CollageTile(item=t.item, w_mm=t.w_mm * scale2, h_mm=r.h_mm * scale2)
                            for t in r.tiles
                        ],
                        h_mm=r.h_mm * scale2,
                        cap_h_mm=r.cap_h_mm,
                    )
                    for r in rows
                ]
            total_h = sum(r.h_mm + r.cap_h_mm for r in rows) + gy * max(0, len(rows) - 1)
        else:
            scale = 1.0
            rows = raw_rows
            total_h = raw_total_h

        img_area = sum(t.w_mm * t.h_mm for r in rows for t in r.tiles)
        area_cov = img_area / max(1.0, avail_w * avail_h)

        scale_pen = 0.0
        if scale < 0.86:
            scale_pen = ((0.86 - scale) * 115.0) ** 2
        if scale < 0.78:
            scale_pen += 2200.0

        row_heights = [r.h_mm for r in rows]
        mean_h = sum(row_heights) / len(row_heights)
        variance = sum((h - mean_h) ** 2 for h in row_heights) / len(row_heights)
        small_tile_penalty = sum(
            max(0.0, 23.0 - t.h_mm) ** 2 * 3.0 + max(0.0, 30.0 - t.w_mm) ** 2 * 1.5
            for r in rows
            for t in r.tiles
        )

        # Balance row counts on continuation spreads
        balance_pen = 0.0
        if not hero_first_row_pref and len(rows) >= 2:
            lens = [len(r.tiles) for r in rows]
            if max(lens) - min(lens) >= 2:
                balance_pen = 180.0 * (max(lens) - min(lens) - 1)

        # Hero preference on Page 1: strongly reward a large #1 hero (especially GIF mid-frames & n==3)
        hero_penalty = 0.0
        if hero_first_row_pref and n >= 3:
            r1_len = len(rows[0].tiles)
            first_is_gif = items[0].is_gif
            if r1_len == 1:
                hero_penalty = -520.0 if first_is_gif else -320.0
            elif r1_len == 2:
                hero_penalty = -100.0 if not first_is_gif else 80.0
            else:
                hero_penalty = 400.0 * (r1_len - 2)
            if len(rows) > 1 and rows[0].h_mm < rows[1].h_mm * 0.82:
                hero_penalty += 450.0

        score = (
            (1.0 - area_cov) * 3000.0
            + scale_pen
            + variance * 0.28
            + small_tile_penalty
            + balance_pen
            + hero_penalty
        )
        if score < best_score:
            best_score = score
            best_rows = rows
            best_total_h = total_h

    assert best_rows is not None
    return best_rows, best_total_h


# --------------------------------------------------------------------------- #
# HTML & CSS Rendering
# --------------------------------------------------------------------------- #
def build_css(theme: Dict[str, str], orientation: str, font_rels: Dict[int, str]) -> str:
    is_land = orientation == "landscape"
    page_w = "297mm" if is_land else "210mm"
    page_h = "209.8mm" if is_land else "296.8mm"
    css_size = "A4 landscape" if is_land else "A4 portrait"

    font_faces = "\n".join(
        f"""@font-face {{
  font-family: "Lexend";
  src: url("{rel}") format("truetype");
  font-weight: {w};
  font-style: normal;
}}"""
        for w, rel in sorted(font_rels.items())
    )

    return f"""
{font_faces}

@page {{
  size: {css_size};
  margin: 0;
}}

:root {{
  --bg-top: {theme["bg_top"]};
  --bg-mid: {theme["bg_mid"]};
  --bg-bot: {theme["bg_bot"]};
  --bg: {theme["bg"]};
  --bg-elev: {theme["bg_elev"]};
  --bg-frame: {theme["bg_frame"]};
  --text: {theme["text"]};
  --text-soft: {theme["text_soft"]};
  --text-faint: {theme["text_faint"]};
  --line: {theme["line"]};
  --line-strong: {theme["line_strong"]};
  --accent: {theme["accent"]};
  --badge-bg: {theme["badge_bg"]};
  --badge-text: {theme["badge_text"]};
  --veil-top: {theme["veil_top"]};
  --veil-bot: {theme["veil_bot"]};
}}

* {{
  box-sizing: border-box;
  -webkit-print-color-adjust: exact !important;
  print-color-adjust: exact !important;
}}

html, body {{
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--text);
  font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-weight: 400;
  -webkit-font-smoothing: antialiased;
}}

a {{
  color: inherit;
  text-decoration: none;
}}

.page {{
  position: relative;
  width: {page_w};
  height: {page_h};
  overflow: hidden;
  page-break-after: always;
  break-after: page;
  background:
    radial-gradient(125% 85% at 50% -15%, rgba(255, 255, 255, 0.04), rgba(255, 255, 255, 0) 58%),
    linear-gradient(165deg, var(--bg-top) 0%, var(--bg-mid) 52%, var(--bg-bot) 100%);
  display: flex;
  flex-direction: column;
}}

.page:last-child {{
  page-break-after: auto;
  break-after: auto;
}}

/* Running Header & Footer */
.page__inner {{
  width: 100%;
  height: 100%;
  padding: {"9.5mm 12mm 8.5mm" if is_land else "10mm 11mm 9mm"};
  display: flex;
  flex-direction: column;
}}

.run-head {{
  flex: 0 0 8mm;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--line);
  padding-bottom: 2mm;
  margin-bottom: 4mm;
  font-size: 7.2pt;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.run-head__brand {{
  color: var(--text-soft);
  letter-spacing: 0.08em;
}}

.run-foot {{
  flex: 0 0 6.5mm;
  margin-top: auto;
  padding-top: 2mm;
  border-top: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 7.2pt;
  color: var(--text-faint);
  font-variant-numeric: tabular-nums;
}}

.run-foot__link {{
  color: var(--text-soft);
  border-bottom: 1px solid var(--line);
}}

.page-body {{
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
}}

/* ----------------------------------------------------------- Cover Page */
.cover {{
  padding: 0;
  justify-content: space-between;
}}

.cover__hero {{
  position: relative;
  width: 100%;
  flex: {"0 0 auto" if is_land else "0 0 auto"};
  margin-top: {"0" if is_land else "0"};
  border-bottom: 1px solid var(--line);
  background: var(--bg-frame);
}}

.cover__img {{
  display: block;
  width: 100%;
  height: auto;
}}

.cover__veil {{
  position: absolute;
  inset: 0;
  background: linear-gradient(
    to bottom,
    var(--veil-top) 0%,
    rgba(0, 0, 0, 0) 42%,
    var(--veil-bot) 100%
  );
}}

.cover__band-strip {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: {"3mm 14mm" if is_land else "4mm 12mm"};
  border-bottom: 1px solid var(--line);
  background: var(--bg-elev);
  font-size: 7.5pt;
  letter-spacing: 0.24em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.cover__content {{
  flex: 1 1 auto;
  padding: {"6mm 14mm 7mm" if is_land else "12mm 12mm 11mm"};
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  align-items: stretch;
  gap: {"4mm" if is_land else "8mm"};
}}

.cover__top-row {{
  display: flex;
  flex-direction: {"row" if is_land else "column"};
  justify-content: space-between;
  align-items: {"flex-end" if is_land else "stretch"};
  gap: {"10mm" if is_land else "6mm"};
}}

.cover__pillars-wrap {{
  display: flex;
  flex-direction: column;
  gap: {"2mm" if is_land else "2.5mm"};
}}

.cover__pillars-label {{
  margin: 0;
  font-size: 7.2pt;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.cover__pillars {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 3.5mm;
}}

.cover__pillar {{
  border: 1px solid var(--line);
  background: var(--bg-elev);
  padding: {"3mm 3.8mm" if is_land else "4mm 4mm"};
  display: flex;
  flex-direction: column;
  gap: {"1.1mm" if is_land else "1.5mm"};
}}

.cover__pillar-num {{
  font-size: 6.9pt;
  letter-spacing: 0.2em;
  color: var(--text-faint);
}}

.cover__pillar-title {{
  font-size: {"9.2pt" if is_land else "9.8pt"};
  font-weight: 500;
  color: var(--text);
}}

.cover__pillar-desc {{
  font-size: {"7.2pt" if is_land else "7.5pt"};
  line-height: 1.4;
  color: var(--text-soft);
}}

.cover__identity {{
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
}}

.cover__eyebrow {{
  margin: 0 0 {"1.8mm" if is_land else "2.5mm"};
  font-size: 8pt;
  letter-spacing: 0.3em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.cover__name {{
  margin: 0;
  font-weight: 400;
  font-size: {"29pt" if is_land else "35pt"};
  line-height: 1.05;
  letter-spacing: -0.03em;
  color: var(--text);
}}

.cover__tagline {{
  margin: {"1.8mm" if is_land else "2.5mm"} 0 0;
  font-size: {"12pt" if is_land else "14pt"};
  color: var(--text-soft);
  font-weight: 300;
}}

.cover__rule {{
  width: 14mm;
  height: 2px;
  background: var(--text);
  opacity: 0.45;
  margin-top: {"3.5mm" if is_land else "5mm"};
}}

.cover__summary {{
  margin: {"3.5mm" if is_land else "5mm"} 0 0;
  font-size: {"8.3pt" if is_land else "9pt"};
  line-height: {"1.48" if is_land else "1.55"};
  color: var(--text-soft);
  max-width: {"152mm" if is_land else "172mm"};
}}

.cover__meta {{
  display: flex;
  flex-direction: column;
  align-items: {"flex-end" if is_land else "flex-start"};
  justify-content: flex-end;
  gap: 3mm;
  flex-shrink: 0;
}}

.pill-row {{
  display: flex;
  flex-wrap: wrap;
  gap: 2mm;
}}

.pill {{
  display: inline-flex;
  align-items: center;
  gap: 1.5mm;
  border: 1px solid var(--line);
  background: var(--bg-elev);
  color: var(--text);
  padding: 1.7mm 3mm;
  font-size: 7.8pt;
  line-height: 1.2;
}}

.pill__arrow {{
  opacity: 0.65;
  font-size: 0.9em;
}}

/* --------------------------------------------------- About & Experience */
.intro-grid {{
  flex: 1 1 auto;
  display: {"grid" if is_land else "flex"};
  {"grid-template-columns: 1.05fr 1fr; gap: 10mm;" if is_land else "flex-direction: column; gap: 7mm;"}
  align-items: stretch;
}}

.intro-about {{
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding-right: {"2mm" if is_land else "0"};
}}

.intro-about__eyebrow {{
  margin: 0 0 2mm;
  font-size: 7.5pt;
  letter-spacing: 0.28em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.intro-about__name {{
  margin: 0;
  font-size: {"24pt" if is_land else "23pt"};
  font-weight: 400;
  letter-spacing: -0.025em;
  line-height: 1.08;
}}

.intro-about__tagline {{
  margin: 2mm 0 4.5mm;
  font-size: 11pt;
  color: var(--text-soft);
  font-weight: 300;
}}

.intro-about__bio {{
  margin: 0;
  font-size: {"8.7pt" if is_land else "8.8pt"};
  line-height: 1.62;
  color: var(--text-soft);
}}

.intro-about__foot {{
  margin-top: 5mm;
  padding-top: 4mm;
  border-top: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  gap: 2.5mm;
}}

.intro-exp {{
  {"border-left: 1px solid var(--line); padding-left: 9mm;" if is_land else "border-top: 1px solid var(--line); padding-top: 5mm;"}
  display: flex;
  flex-direction: column;
}}

.exp-head {{
  margin: 0 0 4mm;
  font-size: 8pt;
  letter-spacing: 0.26em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.exp-list {{
  display: {"flex" if is_land else "grid"};
  {"flex-direction: column; gap: 4mm;" if is_land else "grid-template-columns: 1fr 1fr; gap: 5mm 7mm;"}
}}

.exp-item {{
  position: relative;
  padding-left: 4.5mm;
}}

.exp-item::before {{
  content: "";
  position: absolute;
  left: 0;
  top: 1.45mm;
  width: 1.5mm;
  height: 1.5mm;
  background: var(--text-soft);
}}

.exp-item__top {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 2mm;
  flex-wrap: wrap;
}}

.exp-item__name {{
  font-size: 9.2pt;
  font-weight: 500;
  color: var(--text);
}}

.exp-item__date {{
  font-size: 7.2pt;
  color: var(--text-faint);
  font-variant-numeric: tabular-nums;
}}

.exp-item__role {{
  font-size: 8pt;
  color: var(--text-soft);
  margin-top: 0.6mm;
}}

.exp-item__desc {{
  margin: 1mm 0 0;
  font-size: 7.6pt;
  line-height: 1.45;
  color: var(--text-faint);
}}

/* ----------------------------------------------------- Table of Contents */
.toc-header {{
  margin-bottom: {"5mm" if is_land else "3mm"};
}}

.toc-eyebrow {{
  margin: 0 0 1.2mm;
  font-size: 7.5pt;
  letter-spacing: 0.28em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.toc-title {{
  margin: 0;
  font-size: {"20pt" if is_land else "18pt"};
  font-weight: 400;
  letter-spacing: -0.02em;
}}

.toc-grid {{
  flex: 1 1 auto;
  display: {"grid" if is_land else "flex"};
  {"grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6mm;" if is_land else "flex-direction: column; gap: 3.2mm;"}
  align-items: stretch;
}}

.toc-col {{
  border: 1px solid var(--line);
  background: var(--bg-elev);
  padding: {"4.5mm 4.5mm" if is_land else "3mm 4.2mm"};
  display: flex;
  flex-direction: column;
}}

.toc-col__head {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding-bottom: {"2.5mm" if is_land else "1.6mm"};
  margin-bottom: {"3mm" if is_land else "1.8mm"};
  border-bottom: 1px solid var(--line);
}}

.toc-col__num {{
  font-size: 7.2pt;
  letter-spacing: 0.2em;
  color: var(--text-faint);
}}

.toc-col__name {{
  font-size: {"10.5pt" if is_land else "9.8pt"};
  font-weight: 400;
  color: var(--text);
}}

.toc-list {{
  display: flex;
  flex-direction: column;
  gap: {"2.4mm" if is_land else "1.1mm"};
}}

.toc-row {{
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 2mm;
  padding-bottom: {"2mm" if is_land else "1.0mm"};
  border-bottom: 1px solid var(--line);
  font-size: {"8.1pt" if is_land else "7.8pt"};
}}

.toc-row:last-child {{
  border-bottom: none;
  padding-bottom: 0;
}}

.toc-row__left {{
  min-width: 0;
  display: flex;
  flex-direction: {"column" if is_land else "row"};
  {"flex-wrap: wrap; align-items: baseline; gap: 1.5mm;" if not is_land else ""}
}}

.toc-row__title {{
  color: var(--text);
  font-weight: 400;
}}

.toc-row__sub {{
  font-size: {"7pt" if is_land else "6.9pt"};
  color: var(--text-faint);
  margin-top: {"0.3mm" if is_land else "0"};
}}

.toc-row__award {{
  color: var(--text-soft);
  margin-left: 1mm;
}}

.toc-row__page {{
  flex: 0 0 auto;
  font-size: 7.8pt;
  color: var(--text-soft);
  font-variant-numeric: tabular-nums;
  border: 1px solid var(--line);
  padding: 0.5mm 1.8mm;
  background: var(--bg);
}}

/* ------------------------------------------------------- Chapter Divider */
.divider-wrap {{
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  padding: {"4mm 18mm" if is_land else "8mm 8mm"};
}}

.divider__num {{
  font-size: 8.5pt;
  letter-spacing: 0.32em;
  text-transform: uppercase;
  color: var(--text-faint);
  margin-bottom: 3mm;
}}

.divider__title {{
  margin: 0;
  font-size: {"30pt" if is_land else "28pt"};
  font-weight: 400;
  letter-spacing: -0.025em;
  color: var(--text);
}}

.divider__rule {{
  width: 12mm;
  height: 2px;
  background: var(--text);
  opacity: 0.42;
  margin: 4.5mm auto 7mm;
}}

.divider__list {{
  width: 100%;
  max-width: {"190mm" if is_land else "164mm"};
  border: 1px solid var(--line);
  background: var(--bg-elev);
  text-align: left;
  padding: 3.5mm 5mm;
  display: {"grid" if is_land else "flex"};
  {"grid-template-columns: 1fr 1fr; gap: 2.5mm 8mm;" if is_land else "flex-direction: column; gap: 2.5mm;"}
}}

.divider__item {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 2mm;
  padding: 1.5mm 0;
  border-bottom: 1px solid var(--line);
  font-size: 8.4pt;
}}

.divider__item-title {{
  color: var(--text);
}}

.divider__item-meta {{
  font-size: 7.3pt;
  color: var(--text-faint);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}}

/* -------------------------------------------------------- Project Layout */
.proj-land {{
  flex: 1 1 auto;
  display: grid;
  grid-template-columns: 84mm minmax(0, 1fr);
  gap: 7mm;
  align-items: start;
}}

.proj-land--topband {{
  display: flex;
  flex-direction: column;
  gap: 4.5mm;
}}

.proj-port {{
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 4mm;
}}

.proj-info {{
  display: flex;
  flex-direction: column;
  min-width: 0;
}}

.proj-info--band {{
  border-bottom: 1px solid var(--line);
  padding-bottom: 3.5mm;
}}

.proj-kicker {{
  font-size: 6.9pt;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--text-faint);
  margin-bottom: 1.5mm;
}}

.proj-head {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 3mm;
  flex-wrap: wrap;
}}

.proj-title {{
  margin: 0;
  font-size: {"16.5pt" if is_land else "15.5pt"};
  font-weight: 400;
  letter-spacing: -0.02em;
  line-height: 1.15;
  color: var(--text);
}}

.proj-company {{
  font-size: 7.8pt;
  color: var(--text-faint);
  line-height: 1.3;
  margin-top: 1mm;
}}

.proj-desc {{
  margin: {"3.2mm 0 3.5mm" if is_land else "2.2mm 0 2.6mm"};
  font-size: {"8.2pt" if is_land else "8.0pt"};
  line-height: {"1.55" if is_land else "1.48"};
  color: var(--text-soft);
}}

.tags-wrap {{
  display: flex;
  flex-wrap: wrap;
  gap: 1.4mm;
  margin-bottom: {"2.8mm" if is_land else "2mm"};
}}

.tags-wrap:last-child {{
  margin-bottom: 0;
}}

.tag {{
  font-size: 6.8pt;
  line-height: 1.2;
  padding: 1.1mm 2.1mm;
  border: 1px solid var(--line);
  background: var(--bg-elev);
  color: var(--text-soft);
  white-space: nowrap;
}}

.tag--link {{
  color: var(--text);
  border-color: var(--line-strong);
}}

.tag--award {{
  border: none;
  background: none;
  padding: 0.4mm 0;
  font-size: 7.5pt;
  color: var(--text);
  margin-right: 3mm;
}}

.tag--award::before {{
  content: "★";
  margin-right: 1.2mm;
  color: var(--text-soft);
}}

.proj-cont-head {{
  flex: 0 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 1px solid var(--line);
  padding-bottom: 2.2mm;
  margin-bottom: 3.5mm;
}}

.proj-cont-head__title {{
  margin: 0;
  font-size: 13.5pt;
  font-weight: 400;
  letter-spacing: -0.015em;
}}

.proj-cont-head__sub {{
  font-size: 7.6pt;
  color: var(--text-faint);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}}

/* --------------------------------------------------------------- Collage */
.collage-box {{
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  overflow: hidden;
}}

.collage-rows {{
  display: flex;
  flex-direction: column;
  gap: 3.2mm;
  width: 100%;
}}

.collage-row {{
  display: flex;
  justify-content: center;
  align-items: flex-start;
  gap: 3mm;
  width: 100%;
}}

.tile {{
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  flex: 0 0 auto;
}}

.tile__frame {{
  position: relative;
  width: 100%;
  background: var(--bg-frame);
  outline: 1px solid var(--line);
  outline-offset: -1px;
  overflow: hidden;
}}

.tile__img {{
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}}

.tile__badge {{
  position: absolute;
  top: 1.5mm;
  right: 1.5mm;
  padding: 0.65mm 1.5mm;
  background: var(--badge-bg);
  border: 1px solid var(--line-strong);
  color: var(--badge-text);
  font-size: 5.5pt;
  letter-spacing: 0.08em;
  line-height: 1.1;
}}

.tile__caption {{
  margin-top: 1.1mm;
  font-size: 6.2pt;
  line-height: 1.24;
  color: var(--text-soft);
  text-align: left;
  word-break: break-word;
}}

.tile__num {{
  color: var(--text-faint);
  font-variant-numeric: tabular-nums;
  margin-right: 1mm;
}}

/* ---------------------------------------------------------- Contact Page */
.contact-wrap {{
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  padding: 10mm;
}}

.contact-label {{
  margin: 0 0 3mm;
  font-size: 8.2pt;
  letter-spacing: 0.3em;
  text-transform: uppercase;
  color: var(--text-faint);
}}

.contact-email {{
  font-size: {"24pt" if is_land else "21pt"};
  font-weight: 400;
  letter-spacing: -0.02em;
  color: var(--text);
  border-bottom: 1.5px solid var(--line-strong);
  padding-bottom: 1.5mm;
}}

.contact-socials {{
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 2.5mm;
  margin-top: 8mm;
}}

.social-btn {{
  display: inline-flex;
  align-items: center;
  gap: 2mm;
  padding: 2.6mm 4.6mm;
  border: 1px solid var(--line);
  background: var(--bg-elev);
  color: var(--text);
  font-size: 8.8pt;
}}

.contact-note {{
  margin: 8mm 0 0;
  max-width: 130mm;
  font-size: 8.2pt;
  line-height: 1.55;
  color: var(--text-faint);
}}

.contact-credit {{
  margin: 8mm 0 0;
  font-size: 8pt;
  color: var(--text-faint);
}}
"""


def render_collage_html(
    rows: List[CollageRow], box_w: float, box_h: float, total_h: float
) -> str:
    rows_html: List[str] = []
    for row in rows:
        tiles_html: List[str] = []
        for tile in row.tiles:
            it = tile.item
            badge = '<span class="tile__badge">&#9654; DEMO</span>' if it.is_gif else ""
            cap_html = ""
            if it.caption:
                cap_html = (
                    f'<figcaption class="tile__caption">'
                    f'<span class="tile__num">{it.index:02d}</span>{esc(it.caption)}'
                    f"</figcaption>"
                )
            tiles_html.append(
                f'<figure class="tile" style="width: {tile.w_mm:.2f}mm;">'
                f'  <div class="tile__frame" style="height: {tile.h_mm:.2f}mm;">'
                f'    <img class="tile__img" src="{esc(it.rel_src)}" alt="{esc(it.caption)}" />'
                f"    {badge}"
                f"  </div>"
                f"  {cap_html}"
                f"</figure>"
            )
        rows_html.append(f'<div class="collage-row">{"".join(tiles_html)}</div>')
    return (
        f'<div class="collage-box" style="width: {box_w:.2f}mm; height: {box_h:.2f}mm;">'
        f'  <div class="collage-rows">{"".join(rows_html)}</div>'
        f"</div>"
    )


def render_tags_block(p: ProjectData) -> str:
    parts: List[str] = []
    if p.links:
        l_html = "".join(
            f'<a class="tag tag--link" href="{esc(l["url"])}">{esc(l["label"])} &#8599;</a>'
            for l in p.links
        )
        parts.append(f'<div class="tags-wrap">{l_html}</div>')
    if p.achievements:
        a_html = "".join(
            f'<span class="tag tag--award">{esc(a)}</span>' for a in p.achievements
        )
        parts.append(f'<div class="tags-wrap">{a_html}</div>')
    if p.skills:
        s_html = "".join(f'<span class="tag">{esc(s)}</span>' for s in p.skills)
        parts.append(f'<div class="tags-wrap">{s_html}</div>')
    return "".join(parts)


def estimate_portrait_info_height_mm(p: ProjectData) -> float:
    """Estimate top info band height on Portrait P1 so collage gets exact remaining space."""
    h = 12.5
    if p.description:
        chars_per_line = 116.0
        lines = max(2, math.ceil(len(p.description) / chars_per_line))
        h += lines * 3.9 + 4.0
    if p.links:
        h += 6.5
    if p.achievements:
        h += 5.5
    if p.skills:
        skill_chars = sum(len(s) + 5 for s in p.skills)
        s_lines = max(1, math.ceil(skill_chars / 100.0))
        h += s_lines * 5.8 + 1.0
    return min(84.0, max(38.0, h + 3.0))


def wrap_chrome_page(
    section_label: str,
    page_num: int,
    total_pages: int,
    body_html: str,
    page_id: str = "",
) -> str:
    id_attr = f' id="{esc(page_id)}"' if page_id else ""
    return f"""
<section class="page"{id_attr}>
  <div class="page__inner">
    <header class="run-head">
      <span class="run-head__brand">{esc(PROFILE_INFO["name"])}</span>
      <span>{esc(section_label)}</span>
    </header>
    <div class="page-body">
      {body_html}
    </div>
    <footer class="run-foot">
      <a class="run-foot__link" href="{esc(PROFILE_INFO["web_url"])}">samudrajs.github.io/Portfolio-Website</a>
      <span>{page_num:02d} / {total_pages:02d}</span>
    </footer>
  </div>
</section>
"""


def build_html_document(
    orientation: str,
    theme_name: str,
    raw_data: dict,
    bio_text: str,
    categories: List[Tuple[str, str, List[ProjectData]]],
    font_rels: Dict[int, str],
    cover_rel: str,
) -> Tuple[str, int]:
    theme = THEMES[theme_name]
    is_land = orientation == "landscape"
    spread_map = SPREAD_P1_LANDSCAPE if is_land else SPREAD_P1_PORTRAIT

    # Compute deterministic page numbers for TOC and chapter dividers
    page_counter = 3  # Page 1 Cover, Page 2 About+Exp, Page 3 TOC
    cat_pages: Dict[str, int] = {}
    proj_pages: Dict[str, Tuple[int, Optional[int]]] = {}

    for cat_name, cat_slug, projs in categories:
        page_counter += 1
        cat_pages[cat_slug] = page_counter
        for p in projs:
            page_counter += 1
            p1 = page_counter
            if p.title in spread_map and len(p.images) > spread_map[p.title]:
                page_counter += 1
                p2: Optional[int] = page_counter
            else:
                p2 = None
            proj_pages[p.slug] = (p1, p2)

    page_counter += 1
    contact_page_num = page_counter
    total_pages = contact_page_num

    pages_html: List[str] = []

    pillar_cards = []
    for idx_c, (c_name, c_slug, c_projs) in enumerate(categories, 1):
        sample_titles = ", ".join(p.title for p in c_projs[:3])
        if len(c_projs) > 3:
            sample_titles += ", & more"
        pillar_cards.append(
            f'<a class="cover__pillar" href="#cat-{esc(c_slug)}">'
            f'  <span class="cover__pillar-num">0{idx_c} &middot; {len(c_projs)} PROJECTS</span>'
            f'  <span class="cover__pillar-title">{esc(c_name)}</span>'
            f'  <span class="cover__pillar-desc">{esc(sample_titles)}</span>'
            f"</a>"
        )
    cover_pillars_html = (
        f'<div class="cover__pillars-wrap">'
        f'  <p class="cover__pillars-label">Click to jump to category</p>'
        f'  <div class="cover__pillars">{"".join(pillar_cards)}</div>'
        f"</div>"
    )

    cover_identity_html = f"""
    <div class="cover__identity">
      <p class="cover__eyebrow">Portfolio &middot; Selected Engineering Works</p>
      <h1 class="cover__name">{esc(PROFILE_INFO["name"])}</h1>
      <p class="cover__tagline">{esc(PROFILE_INFO["tagline"])}</p>
      <div class="cover__rule"></div>
      <p class="cover__summary">
        Engineering project lead and hardware builder driving multidisciplinary teams from
        first-principles design to validated physical systems. Experienced in leading mechanical,
        electrical, and research initiatives — spanning bio-inspired robotics, electric vehicles,
        FEA/CFD &amp; physics simulation (ANSYS, MuJoCo), custom PCBs, reinforcement learning,
        and DFM-ready product development.
      </p>
    </div>
"""

    cover_pills_html = f"""
    <div class="cover__meta">
      <div class="pill-row">
        <a class="pill" href="{esc(PROFILE_INFO["web_url"])}">Web Portfolio <span class="pill__arrow">&#8599;</span></a>
        <a class="pill" href="{esc(PROFILE_INFO["linkedin_url"])}">LinkedIn <span class="pill__arrow">&#8599;</span></a>
        <a class="pill" href="{esc(PROFILE_INFO["instagram_url"])}">Instagram <span class="pill__arrow">&#8599;</span></a>
        <a class="pill" href="mailto:{esc(PROFILE_INFO["email"])}">{esc(PROFILE_INFO["email"])}</a>
      </div>
    </div>
"""

    if is_land:
        cover_body_html = f"""
  <div class="cover__content">
    <div class="cover__top-row">
      {cover_identity_html}
      {cover_pills_html}
    </div>
    {cover_pillars_html}
  </div>
"""
    else:
        cover_body_html = f"""
  <div class="cover__content">
    {cover_identity_html}
    {cover_pillars_html}
    {cover_pills_html}
  </div>
"""

    # ---- Page 1: Cover Page ----
    pages_html.append(f"""
<section class="page cover" id="cover">
  <div class="cover__hero">
    <img class="cover__img" src="{cover_rel}" alt="Portfolio cover" />
    <div class="cover__veil"></div>
  </div>
  <div class="cover__band-strip">
    <span>Decipede &middot; MAIM Lab</span>
    <span>Turtlebot &middot; Bio Dynamics Lab</span>
    <span>Bat-Inspired Drone Perching</span>
  </div>
  {cover_body_html}
</section>
""")

    # ---- Page 2: About & Work Experience ----
    exp_items_html = "".join(
        f"""
        <div class="exp-item">
          <div class="exp-item__top">
            <span class="exp-item__name">{esc(ex["company"])}</span>
            <span class="exp-item__date">{esc(ex["date"])}</span>
          </div>
          <div class="exp-item__role">{esc(ex["role"])}</div>
          <p class="exp-item__desc">{esc(ex["description"])}</p>
        </div>
        """
        for ex in raw_data.get("experience", [])
    )
    about_body = f"""
<div class="intro-grid">
  <div class="intro-about">
    <div>
      <p class="intro-about__eyebrow">Profile &amp; Background</p>
      <h2 class="intro-about__name">{esc(PROFILE_INFO["name"])}</h2>
      <p class="intro-about__tagline">{esc(PROFILE_INFO["tagline"])}</p>
      <p class="intro-about__bio">{esc(bio_text)}</p>
    </div>
    <div class="intro-about__foot">
      <div class="pill-row">
        <a class="pill" href="mailto:{esc(PROFILE_INFO["email"])}">Email <span class="pill__arrow">&#8599;</span></a>
        <a class="pill" href="{esc(PROFILE_INFO["web_url"])}">Web Portfolio <span class="pill__arrow">&#8599;</span></a>
        <a class="pill" href="{esc(PROFILE_INFO["linkedin_url"])}">LinkedIn <span class="pill__arrow">&#8599;</span></a>
        <a class="pill" href="{esc(PROFILE_INFO["instagram_url"])}">Instagram <span class="pill__arrow">&#8599;</span></a>
      </div>
    </div>
  </div>
  <div class="intro-exp">
    <h3 class="exp-head">Experience</h3>
    <div class="exp-list">{exp_items_html}</div>
  </div>
</div>
"""
    pages_html.append(wrap_chrome_page("About & Experience", 2, total_pages, about_body, "about"))

    # ---- Page 3: Table of Contents ----
    toc_cols_html: List[str] = []
    for c_idx, (cat_name, cat_slug, projs) in enumerate(categories, 1):
        rows_str = []
        for p in projs:
            p1, p2 = proj_pages[p.slug]
            pg_str = f"{p1:02d}&ndash;{p2:02d}" if p2 else f"{p1:02d}"
            award_mark = ' <span class="toc-row__award">&#9733;</span>' if p.achievements else ""
            show_comp_toc = p.company and p.company.strip().lower() != p.title.strip().lower()
            sub_text = p.company if show_comp_toc else ""
            sub_html = (
                f'    <span class="toc-row__sub">{esc(("— " if not is_land else "") + sub_text)}</span>'
                if sub_text
                else ""
            )
            rows_str.append(
                f'<a class="toc-row" href="#proj-{esc(p.slug)}">'
                f'  <span class="toc-row__left">'
                f'    <span class="toc-row__title">{esc(p.title)}{award_mark}</span>'
                f"{sub_html}"
                f"  </span>"
                f'  <span class="toc-row__page">{pg_str}</span>'
                f"</a>"
            )
        toc_cols_html.append(
            f'<div class="toc-col">'
            f'  <div class="toc-col__head">'
            f'    <a class="toc-col__name" href="#cat-{esc(cat_slug)}">{esc(cat_name)}</a>'
            f'    <span class="toc-col__num">0{c_idx}</span>'
            f"  </div>"
            f'  <div class="toc-list">{"".join(rows_str)}</div>'
            f"</div>"
        )
    toc_body = f"""
<div class="toc-header">
  <p class="toc-eyebrow">Index</p>
  <h2 class="toc-title">Project Directory</h2>
</div>
<div class="toc-grid">{"".join(toc_cols_html)}</div>
"""
    pages_html.append(wrap_chrome_page("Project Directory", 3, total_pages, toc_body, "toc"))

    # ---- Categories & Projects ----
    for c_idx, (cat_name, cat_slug, projs) in enumerate(categories, 1):
        div_pg = cat_pages[cat_slug]
        div_items = "".join(
            f'<a class="divider__item" href="#proj-{esc(p.slug)}">'
            f'  <span class="divider__item-title">{esc(p.title)}'
            f'{" &#9733;" if p.achievements else ""}</span>'
            f'  <span class="divider__item-meta">'
            f'    p.{proj_pages[p.slug][0]:02d}'
            f'{"–" + f"{proj_pages[p.slug][1]:02d}" if proj_pages[p.slug][1] else ""}'
            f"  </span>"
            f"</a>"
            for p in projs
        )
        div_body = f"""
<div class="divider-wrap">
  <div class="divider__num">Section 0{c_idx}</div>
  <h2 class="divider__title">{esc(cat_name)}</h2>
  <div class="divider__rule"></div>
  <div class="divider__list">{div_items}</div>
</div>
"""
        pages_html.append(
            wrap_chrome_page(cat_name, div_pg, total_pages, div_body, f"cat-{cat_slug}")
        )

        # Render each project
        for p in projs:
            p1, p2 = proj_pages[p.slug]
            if p2 is not None:
                split_n = spread_map[p.title]
                if p.title == "And more" and len(p.images) >= 13:
                    split_n = 5
                imgs_p1 = p.images[:split_n]
                imgs_p2 = p.images[split_n:]
            else:
                imgs_p1 = p.images
                imgs_p2 = []

            tags_html = render_tags_block(p)
            show_comp = p.company and p.company.strip().lower() != p.title.strip().lower()
            comp_html = f'<div class="proj-company">{esc(p.company)}</div>' if show_comp else ""
            spread_note = " (1/2)" if imgs_p2 else ""

            if is_land:
                # Landscape P1
                if len(imgs_p1) == 1:
                    # Single wide schematic showcase (Programmable Guitar Pedal)
                    info_html = f"""
<div class="proj-info proj-info--band">
  <div class="proj-kicker">{esc(cat_name)}</div>
  <div class="proj-head">
    <h2 class="proj-title">{esc(p.title)}</h2>
    {comp_html}
  </div>
  <p class="proj-desc">{esc(p.description)}</p>
  {tags_html}
</div>
"""
                    box_w, box_h = 273.0, 120.0
                    rows, tot_h = pack_collage(imgs_p1, box_w, box_h, max_per_row=1)
                    col_html = render_collage_html(rows, box_w, box_h, tot_h)
                    p1_body = f'<div class="proj-land proj-land--topband">{info_html}{col_html}</div>'
                else:
                    info_html = f"""
<div class="proj-info">
  <div class="proj-kicker">{esc(cat_name)}{spread_note}</div>
  <h2 class="proj-title">{esc(p.title)}</h2>
  {comp_html}
  <p class="proj-desc">{esc(p.description)}</p>
  {tags_html}
</div>
"""
                    box_w, box_h = 182.0, 173.0
                    rows, tot_h = pack_collage(
                        imgs_p1, box_w, box_h, max_per_row=4, hero_first_row_pref=True
                    )
                    col_html = render_collage_html(rows, box_w, box_h, tot_h)
                    p1_body = f'<div class="proj-land">{info_html}{col_html}</div>'
            else:
                # Portrait P1
                info_h = estimate_portrait_info_height_mm(p)
                box_w = 188.0
                box_h = 260.0 - info_h - 3.5
                info_html = f"""
<div class="proj-info proj-info--band">
  <div class="proj-kicker">{esc(cat_name)}{spread_note}</div>
  <div class="proj-head">
    <h2 class="proj-title">{esc(p.title)}</h2>
    {comp_html}
  </div>
  <p class="proj-desc">{esc(p.description)}</p>
  {tags_html}
</div>
"""
                rows, tot_h = pack_collage(
                    imgs_p1, box_w, box_h, max_per_row=3, hero_first_row_pref=True
                )
                col_html = render_collage_html(rows, box_w, box_h, tot_h)
                p1_body = f'<div class="proj-port">{info_html}{col_html}</div>'

            pages_html.append(
                wrap_chrome_page(
                    f"{cat_name} · {p.title}",
                    p1,
                    total_pages,
                    p1_body,
                    f"proj-{p.slug}",
                )
            )

            # Page 2 for Option B spreads
            if imgs_p2 and p2 is not None:
                min_r2 = 1
                if is_land:
                    p2_w, p2_h = 273.0, 160.5
                    max_r2 = 5 if len(imgs_p2) >= 13 else 4
                    if len(imgs_p2) >= 10:
                        min_r2 = 3
                else:
                    p2_w, p2_h = 188.0, 248.0
                    max_r2 = 4 if len(imgs_p2) >= 10 else 3

                rows2, tot_h2 = pack_collage(
                    imgs_p2,
                    p2_w,
                    p2_h,
                    max_per_row=max_r2,
                    hero_first_row_pref=False,
                    min_rows=min_r2,
                )
                col2_html = render_collage_html(rows2, p2_w, p2_h, tot_h2)
                p2_body = f"""
<div class="proj-cont-head">
  <h2 class="proj-cont-head__title">{esc(p.title)} <span style="color:var(--text-faint); font-size:9pt;">&mdash; Visual Documentation (2/2)</span></h2>
  <span class="proj-cont-head__sub">{esc(p.company or cat_name)}</span>
</div>
{col2_html}
"""
                pages_html.append(
                    wrap_chrome_page(
                        f"{cat_name} · {p.title} (2/2)",
                        p2,
                        total_pages,
                        p2_body,
                        f"proj-{p.slug}-2",
                    )
                )

    # ---- Closing Contact Page ----
    contact_body = f"""
<div class="contact-wrap">
  <p class="contact-label">Get in Touch</p>
  <a class="contact-email" href="mailto:{esc(PROFILE_INFO["email"])}">{esc(PROFILE_INFO["email"])}</a>
  <div class="contact-socials">
    <a class="social-btn" href="mailto:{esc(PROFILE_INFO["email"])}">Email &#8599;</a>
    <a class="social-btn" href="{esc(PROFILE_INFO["web_url"])}">Web Portfolio &#8599;</a>
    <a class="social-btn" href="{esc(PROFILE_INFO["linkedin_url"])}">LinkedIn &#8599;</a>
    <a class="social-btn" href="{esc(PROFILE_INFO["instagram_url"])}">Instagram ({esc(PROFILE_INFO["instagram_handle"])}) &#8599;</a>
  </div>
  <p class="contact-note">
    Interactive motion demos (12 animated field trials and FEA/CFD simulations) and full-resolution galleries are available on the live web portfolio.
  </p>
  <p class="contact-credit">&copy; {esc(PROFILE_INFO["year"])} {esc(PROFILE_INFO["name"])}</p>
</div>
"""
    pages_html.append(
        wrap_chrome_page("Contact", contact_page_num, total_pages, contact_body, "contact")
    )

    css = build_css(theme, orientation, font_rels)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{esc(PROFILE_INFO["name"])} — Portfolio ({orientation.title()})</title>
  <style>{css}</style>
</head>
<body>
{"".join(pages_html)}
</body>
</html>
"""
    return doc, total_pages


def export_pdf(chrome_exe: Path, html_path: Path, pdf_path: Path) -> None:
    cmd = [
        str(chrome_exe),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--allow-file-access-from-files",
        "--virtual-time-budget=20000",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise RuntimeError(
            f"Headless Chrome export failed (rc={res.returncode}):\n{res.stderr}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Landscape & Portrait Portfolio PDFs.")
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES.keys()),
        default="dark",
        help="Color theme (default: dark)",
    )
    parser.add_argument(
        "--orientation",
        choices=["both", "landscape", "portrait"],
        default="both",
        help="PDF orientation to generate (default: both)",
    )
    parser.add_argument(
        "--quality",
        choices=["balanced", "high", "original"],
        default="balanced",
        help="Image compression preset (default: balanced)",
    )
    parser.add_argument(
        "--include-all-more",
        action="store_true",
        help="Include all 14 images in 'And more' instead of engineering curation (11).",
    )
    args = parser.parse_args()

    theme = THEMES[args.theme]
    chrome_exe = find_browser()
    font_rels = setup_fonts()
    raw_data = load_portfolio_data()
    bio_text = extract_bio_from_index()

    if args.quality != "original" and OPT_DIR.exists():
        shutil.rmtree(OPT_DIR)

    cover_rel = prepare_cover_image(args.quality, theme["bg_frame_rgb"])

    categories = prepare_projects(
        raw_data,
        bg_rgb=theme["bg_frame_rgb"],
        include_all_more=args.include_all_more,
        quality_mode=args.quality,
    )

    orientations = (
        ["landscape", "portrait"] if args.orientation == "both" else [args.orientation]
    )

    for orient in orientations:
        html_str, expected_pages = build_html_document(
            orient, args.theme, raw_data, bio_text, categories, font_rels, cover_rel
        )
        html_path = BUILD_DIR / f"portfolio_{orient}.html"
        html_path.write_text(html_str, encoding="utf-8")

        out_name = f"Samudra_Jit_Saha_Portfolio_{orient.title()}.pdf"
        pdf_path = SCRIPT_DIR / out_name
        export_pdf(chrome_exe, html_path, pdf_path)

        size_mb = pdf_path.stat().st_size / (1024 * 1024)
        print(
            f"Generated {pdf_path.name} ({expected_pages} expected pages, {size_mb:.2f} MB, theme={args.theme}, quality={args.quality})"
        )


if __name__ == "__main__":
    main()
