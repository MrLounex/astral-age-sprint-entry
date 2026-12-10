"""Astral Age Sprint: One Minute of Star Magic.

Generates 8 vertical scenes, a 1004x886 keyframe sheet (keyframes.jpg)
and, via ffmpeg, a 48-second vertical video.mp4 (720x1280, H.264/AAC).
Story: Nara, keeper of the last star-clock, catches a falling star,
plants it on the hill, and wakes the whole sky before dawn.
"""
import math
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
ROOT = Path(__file__).parent
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

SCENES = [
    ("ASTRAL AGE", "The last star-clock\nstopped at midnight."),
    ("A FALLING STAR", "Nara saw one star\nslip from its hook."),
    ("THE CATCH", "She caught it in\na jar of moonlight."),
    ("THE CLIMB", "Up the whispering hill,\nthe star hummed a map."),
    ("THE PLANTING", "She planted it where\nthe old sky began."),
    ("THE BLOOM", "It bloomed into\nten thousand sparks."),
    ("THE CONSTELLATION", "Every spark found\nits ancient name."),
    ("DAWN, ON TIME", "The clock ticked again.\nMorning arrived smiling."),
]
# sky top/bottom per scene: night -> dawn
SKIES = [
    ((8, 10, 48), (38, 24, 92)), ((10, 12, 56), (52, 30, 104)),
    ((12, 16, 64), (66, 38, 112)), ((16, 22, 72), (84, 48, 116)),
    ((22, 30, 82), (104, 62, 118)), ((34, 44, 96), (140, 84, 120)),
    ((52, 66, 112), (188, 116, 122)), ((86, 116, 160), (246, 178, 120)),
]
CONSTELLATION = [(150, 300), (240, 210), (350, 260), (430, 150),
                 (540, 220), (600, 130), (480, 330), (330, 380)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def scene(idx):
    rng = random.Random(42 + idx)
    top, bottom = SKIES[idx]
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        c = lerp(top, bottom, (y / H) ** 1.2)
        for x in range(0, W, 4):
            for dx in range(4):
                px[x + dx, y] = c
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    # moon rises / sun dawns
    mx, my, mr = 540 - idx * 18, 300 - idx * 16, 78
    gd.ellipse([mx - mr, my - mr, mx + mr, my + mr],
               fill=(255, 240, 200) if idx < 7 else (255, 205, 130))
    img = Image.blend(img, Image.blend(img, glow, 0.9).filter(
        ImageFilter.GaussianBlur(60)), 0.55)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr],
              fill=(252, 244, 214, 255) if idx < 7 else (255, 214, 140, 255))
    if idx < 7:  # moon craters
        for cx, cy, cr in [(-26, -18, 13), (20, 26, 10), (30, -34, 8)]:
            d.ellipse([mx + cx - cr, my + cy - cr, mx + cx + cr, my + cy + cr],
                      fill=(232, 220, 190, 160))
    # stars fade as dawn comes
    for _ in range(260 - idx * 22):
        x, y = rng.uniform(0, W), rng.uniform(0, 900)
        r = rng.choice([1, 1, 2, 2, 3])
        a = rng.randint(90, 255)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 240, a))
        if r == 3:
            d.line([x - 9, y, x + 9, y], fill=(255, 255, 220, 110), width=2)
            d.line([x, y - 9, x, y + 9], fill=(255, 255, 220, 110), width=2)
    # constellation grows from scene 4
    if idx >= 3:
        pts = CONSTELLATION[: min(8, idx)]
        if len(pts) > 1:
            d.line(pts, fill=(255, 230, 160, 200), width=3)
        for (x, y) in pts:
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 238, 180, 255))
            d.line([x - 18, y, x + 18, y], fill=(255, 238, 180, 130), width=2)
            d.line([x, y - 18, x, y + 18], fill=(255, 238, 180, 130), width=2)
    # falling star trail (scene 1-2)
    if idx in (1, 2):
        sx, sy = (470, 360) if idx == 1 else (360, 620)
        for i in range(26):
            t = i / 26
            x, y = sx + t * 230, sy - t * 300
            r = 12 * (1 - t) + 1
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(255, 226, 150, int(230 * (1 - t))))
    # hills
    for base, col, amp in [(980, (26, 30, 74, 255), 60),
                           (1060, (16, 20, 54, 255), 46)]:
        pts = [(x, base - amp * math.sin(x / 190 + base) -
                amp * 0.5 * math.sin(x / 83)) for x in range(0, W + 20, 20)]
        d.polygon(pts + [(W, H), (0, H)], fill=col)
    # star-clock tower on the hill
    tx, ty = 118, 1010
    d.polygon([(tx - 34, ty), (tx + 34, ty), (tx + 22, ty - 190),
               (tx - 22, ty - 190)], fill=(10, 12, 38, 255))
    d.polygon([(tx - 40, ty - 190), (tx + 40, ty - 190), (tx, ty - 262)],
              fill=(8, 10, 32, 255))
    d.ellipse([tx - 27, ty - 182, tx + 27, ty - 128],
              fill=(255, 240, 200, 255))
    hand = idx / 7 * math.pi * 1.5 - math.pi / 2
    d.line([tx, ty - 155, tx + 20 * math.cos(hand), ty - 155 + 20 * math.sin(hand)],
           fill=(30, 30, 70, 255), width=5)
    d.line([tx, ty - 155, tx, ty - 172], fill=(30, 30, 70, 255), width=4)
    # Nara silhouette with the star jar, walks right as story goes
    nx, ny = 250 + idx * 42, 1086 - int(14 * math.sin(idx))
    d.ellipse([nx - 17, ny - 118, nx + 17, ny - 84], fill=(6, 8, 28, 255))
    d.polygon([(nx - 26, ny), (nx + 30, ny), (nx + 12, ny - 88),
               (nx - 12, ny - 88)], fill=(6, 8, 28, 255))
    d.line([nx + 8, ny - 72, nx + 46, ny - 52], fill=(6, 8, 28, 255), width=11)
    # the star: in jar, planted, then blooming
    if idx <= 3:
        sx, sy, sr = nx + 58, ny - 58, 15
    elif idx == 4:
        sx, sy, sr = nx + 74, ny - 8, 17
    else:
        sx, sy, sr = 470, 930, 22 + (idx - 5) * 10
    for r, a in [(sr * 3, 46), (sr * 2, 80), (sr, 255)]:
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 224, 140, a))
    if idx >= 5:  # sparks
        for _ in range(90):
            ang, dist = rng.uniform(0, 6.28), rng.uniform(30, 300)
            x, y = sx + dist * math.cos(ang), sy + dist * math.sin(ang) * 0.8
            r = rng.choice([2, 3, 4])
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 232, 170, 220))
    # caption band
    title, body = SCENES[idx]
    d.rectangle([0, H - 208, W, H], fill=(5, 6, 26, 218))
    d.rectangle([0, H - 208, W, H - 202], fill=(255, 214, 120, 255))
    f_title = ImageFont.truetype(BOLD, 40)
    f_body = ImageFont.truetype(SERIF, 37)
    d.text((44, H - 184), f"{idx + 1} · {title}", font=f_title,
           fill=(255, 222, 150, 255))
    d.text((44, H - 126), body, font=f_body, fill=(245, 246, 255, 255),
           spacing=8)
    return img


def main():
    scenes = [scene(i) for i in range(8)]
    sdir = ROOT / "scenes"
    sdir.mkdir(exist_ok=True)
    for i, s in enumerate(scenes):
        s.save(sdir / f"scene-{i + 1}.png")
    sheet = Image.new("RGB", (1004, 886), (5, 6, 26))
    for i, s in enumerate(scenes):
        panel = s.resize((251, 446)).crop((0, 0, 251, 443))
        sheet.paste(panel, ((i % 4) * 251, (i // 4) * 443))
    sheet.save(ROOT / "keyframes.jpg", quality=92)
    print("keyframes.jpg", sheet.size)
    # 48s vertical video: 8 scenes x 6s, gentle zoom, soft generated pad
    inputs = []
    for i in range(8):
        inputs += ["-loop", "1", "-t", "6", "-i", str(sdir / f"scene-{i + 1}.png")]
    fc = "".join(
        f"[{i}:v]scale=720:1280,zoompan=z='min(zoom+0.0006,1.08)':d=180:"
        f"s=720x1280:fps=30[v{i}];" for i in range(8))
    fc += "".join(f"[v{i}]" for i in range(8)) + "concat=n=8:v=1:a=0[v]"
    subprocess.run(
        ["ffmpeg", "-y", *inputs,
         "-f", "lavfi", "-t", "48",
         "-i", "aevalsrc=0.05*sin(2*PI*220*t)+0.04*sin(2*PI*330*t)"
               "+0.03*sin(2*PI*440*t):s=44100",
         "-filter_complex", fc, "-map", "[v]", "-map", "8:a",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-shortest", str(ROOT / "video.mp4")],
        check=True, capture_output=True)
    print("video.mp4 done")


if __name__ == "__main__":
    main()
