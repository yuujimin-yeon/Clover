"""โคลเวอร์สี่ใบจากตัวอักษร  |  pip install numpy pillow imageio imageio-ffmpeg
รัน: python clover.py  ->  clover.mp4      (ดูภาพเดียว: python clover.py 12  ->  clover.png)"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ---------- ปรับเล่นตรงนี้ ----------
W, H, FPS, SECONDS = 720, 1280, 30, 10
LEAVES = 4                          # จำนวนใบของต้นเอก
SPIN = 0.35                         # ความเร็วหมุน (0 = อยู่นิ่ง)
GREEN, LIGHT, PALE = (34, 185, 58), (130, 240, 105), (215, 255, 205)
GOLD = (255, 205, 95)
SMALL = 24                          # จำนวนโคลเวอร์สามใบรอบๆ
SPARKS = 90                         # ละอองแสงสีทอง

FS, f32 = 8, np.float32
TEXT = np.frombuffer("".join(c for c in open(__file__, encoding="utf-8").read() if 32 < ord(c) < 127).encode(), np.uint8)
CX, CY, DIST, FOCAL, TILT = W / 2, 500, 8.0, 2050, np.radians(57)
GROUND = -2.05


def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def glyph_atlas():
    try:
        font = ImageFont.truetype("DejaVuSansMono.ttf", FS)
    except OSError:
        font = ImageFont.load_default(FS)
    atlas = np.zeros((128, FS + 2, FS), f32)
    for c in range(33, 127):
        im = Image.new("L", (FS, FS + 2))
        ImageDraw.Draw(im).text((1, 0), chr(c), 255, font=font)
        atlas[c] = np.asarray(im) / 255
    return atlas


ATLAS = glyph_atlas()
GY, GX = np.mgrid[0:FS + 2, 0:FS]


# ---------- รูปใบ: หัวใจ ปลายแหลมอยู่ตรงกลางต้น ----------
def heart_points(size, seed):
    """จุดตารางที่อยู่ในรูปหัวใจ (x = ซ้าย-ขวา, y = โคน -> ปลาย) + ค่าสีลายใบ"""
    gx, gy = np.meshgrid(np.arange(-1, 1, 0.0165 / size), np.arange(0.01, 1.16, 0.0215 / size))
    x, y = gx.ravel(), gy.ravel()
    r, a = np.hypot(x, y), np.abs(np.arctan2(x, y))
    edge = 1.12 * np.clip(1 - (a / 0.79) ** 3.2, 0, 1) ** 0.46 * (1 - 0.27 * np.exp(-(a / 0.17) ** 2))
    ok = r < edge
    x, y, r, a, edge = x[ok], y[ok], r[ok], a[ok], edge[ok]
    q = r / edge
    band = np.exp(-((q - 0.56 - 0.10 * np.cos(3.2 * a)) / 0.075) ** 2)          # แถบสีอ่อนรูปตัว V
    vein = np.exp(-(x / 0.012) ** 2) + 0.45 * np.clip(np.cos(34 * a - 7 * r), 0, 1) ** 10 * (q > 0.15)
    rim = smooth(0.90, 1.0, q)
    c = f32(GREEN) * (0.55 + 0.55 * q)[:, None]
    for m, k in ((0.62 * band, PALE), (0.45 * np.clip(vein, 0, 1), LIGHT), (0.55 * rim, LIGHT)):
        c = c * (1 - m[:, None]) + f32(k) * m[:, None]
    return x, y, c


def leaf(x, y, az, size, opened, wob):
    """พับอยู่ -> คลี่ออก"""
    cup = np.radians(80 - 64 * opened)                                          # พับตามแนวกลางใบ
    el = np.radians(84 - 72 * opened + wob)
    s = size * (0.18 + 0.82 * opened)
    side = x * np.cos(cup)
    h = np.sqrt(x * x + 0.002) * np.sin(cup) - 0.08 * opened * y ** 2.2 + 0.025 * np.sin(9 * x + 5 * y) * y
    out, up = y * np.cos(el) - h * np.sin(el), y * np.sin(el) + h * np.cos(el)
    return s * np.stack([out * np.cos(az) - side * np.sin(az), up, out * np.sin(az) + side * np.cos(az)], -1)


def leaf_normals(x, y, *a):
    e = 0.01
    n = np.cross(leaf(x, y + e, *a) - leaf(x, y - e, *a), leaf(x + e, y, *a) - leaf(x - e, y, *a))
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    return n * np.where(n[:, 1:2] < 0, -1, 1)


def stem(base, top, grown, radius, bend):
    k = np.linspace(0, 1, int(60 + 60 * np.linalg.norm(top - base)))[:, None] * grown
    a = np.linspace(0, 2 * np.pi, 9 if radius > 0.03 else 5, endpoint=False)[None, :]
    c = base[None] * (1 - k) + top[None] * k + np.sin(np.pi * k) * bend[None]
    ring = np.stack([np.cos(a), 0 * a, np.sin(a)], -1)[0]
    p = (c[:, None] + radius * ring[None]).reshape(-1, 3)
    return p, np.tile(ring, (len(k), 1)), c[-1]


def plan():
    rng = np.random.default_rng(6)
    out = [dict(size=1.0, base=np.array([0.05, GROUND - 0.5, 0.0]), top=np.zeros(3), n=LEAVES, start=0.6, rise=1.5,
                gap=0.40, az=0.4, spin=1, gain=1.0, ph=0.0, bend=np.array([0.16, 0, 0]))]
    pts = []
    while len(pts) < SMALL:                                                     # กระจายไม่ให้ซ้อนกัน
        c = np.stack([rng.uniform(-1.45, 1.45, 30), rng.uniform(-1.3, 1.75, 30)], -1)
        c = c[np.argmax(np.min(np.hypot(*(c[:, None] - np.array(pts + [(0.0, 0.2)])[None]).transpose(2, 0, 1)), 1))]
        pts.append(tuple(c))
    for x, z in pts:
        size = rng.uniform(0.27, 0.40)
        base = np.array([x, GROUND - 0.35, z])
        out.append(dict(size=size, base=base, top=base + [rng.uniform(-0.1, 0.1), rng.uniform(0.42, 0.75), rng.uniform(-0.1, 0.1)],
                        n=3, start=rng.uniform(0.0, 0.9), rise=0.8, gap=0.08, az=rng.uniform(0, 6.3), spin=0,
                        gain=0.50, ph=rng.uniform(0, 6.3), bend=np.array([rng.uniform(-0.08, 0.08), 0, 0])))
    for c in out:
        c["heart"] = heart_points(c["size"], 0)
    return out


PLANTS = plan()


def build(t):
    P, N, C = [np.zeros((0, 3))], [np.zeros((0, 3))], [np.zeros((0, 3))]
    for c in PLANTS:
        g = smooth(0, 1, (t - c["start"]) / c["rise"])
        if g <= 0.01:
            continue
        wind = 0.05 * np.sin(1.1 * t + c["ph"]) + 0.025 * np.sin(2.3 * t + 2 * c["ph"])
        top = c["top"] + np.array([wind, 0, 0.5 * wind])
        p, n, head = stem(c["base"], top, g, 0.034 if c["spin"] else 0.014, c["bend"])
        P.append(p), N.append(n), C.append(np.tile(f32(GREEN) * 0.75 * c["gain"], (len(p), 1)))
        x, y, col = c["heart"]
        for i in range(c["n"]):                                                 # คลี่ทีละใบ
            o = smooth(0, 1, (t - c["start"] - 0.62 * c["rise"] - i * c["gap"]) / 1.2)
            if g < 0.3:
                continue
            a = (c["az"] + SPIN * t * c["spin"] + 2 * np.pi * i / c["n"], c["size"], o, 3 * np.sin(1.3 * t + i + c["ph"]))
            flash = 1 + 1.1 * np.exp(-((o - 0.8) / 0.12) ** 2) * c["spin"]      # วาบตอนใบบานสุด
            P.append(leaf(x, y, *a) + head), N.append(leaf_normals(x, y, *a)), C.append(col * c["gain"] * flash * (0.10 + 0.90 * o ** 1.5))
    return np.concatenate(P), np.concatenate(N), np.concatenate(C)


def project(p):
    c, s = np.cos(TILT), np.sin(TILT)
    y, z = p[:, 1] * c - p[:, 2] * s, p[:, 1] * s + p[:, 2] * c
    d = DIST - z
    return CX + p[:, 0] / d * FOCAL, CY - y / d * FOCAL, d


def stamp(x, y, ch, rgb):
    x, y = x.astype(int) - FS // 2, y.astype(int) - FS // 2
    ok = (x >= 0) & (x < W - FS) & (y >= 0) & (y < H - FS - 2) & (rgb.max(1) > 1.5)
    idx = ((y[ok, None, None] + GY) * W + x[ok, None, None] + GX).ravel()
    ink = ATLAS[ch[ok]]
    return np.stack([np.bincount(idx, (ink * rgb[ok, c, None, None]).ravel(), W * H) for c in range(3)], -1).reshape(H, W, 3)


KEY = np.array([-0.45, 0.80, 0.40]) / np.linalg.norm([-0.45, 0.80, 0.40])
VIEW = np.array([0, np.sin(TILT), np.cos(TILT)])
HALF = (KEY + VIEW) / np.linalg.norm(KEY + VIEW)
_r = np.random.default_rng(2)
RND = _r.random((4, 200000))


def render(t):
    img = np.zeros((H, W, 3))
    p, n, col = build(t)
    if len(p):
        x, y, d = project(p)
        cw = W // 6 + 2
        ok = (x > 0) & (x < W - 1) & (y > 0) & (y < H - 1)
        cell = (np.clip(y, 0, H - 1) // 6).astype(int) * cw + (np.clip(x, 0, W - 1) // 6).astype(int)
        near = np.full((H // 6 + 1) * cw, 99.0)
        np.minimum.at(near, cell[ok], d[ok])
        ok &= d < near[cell] + 0.05                                             # ตัดจุดที่ถูกใบอื่นบัง
        lit = 0.20 + 0.80 * np.clip(n @ KEY, 0, 1) ** 1.3 + 0.55 * np.clip(n @ HALF, 0, 1) ** 40
        lit = lit * np.clip(1.15 - 0.10 * (d - 7.5), 0.5, 1.3)
        i = np.nonzero(ok)[0]
        # ท้ายคลิป: ปลิวขึ้นเป็นละอองจนจอมืด
        gone = np.clip((t - (SECONDS - 2.5) - 0.8 * RND[0, i] - 0.3 * (y[i] / H)) / 1.3, 0, 1)
        e = gone ** 1.6
        sx = x[i] + e * (150 * (RND[1, i] - 0.35) + 40 * np.sin(5 * gone + 6.3 * RND[2, i]))
        sy = y[i] - e * (90 + 330 * RND[3, i])
        c = col[i] * (lit[i] * (1 - gone) ** 1.5)[:, None]
        c = c + f32(GOLD) * (0.55 * gone * (1 - gone))[:, None]
        img += stamp(sx, sy, TEXT[i % len(TEXT)], c)

    # ละอองแสงสีทองลอยรอบๆ
    k = np.arange(SPARKS)
    a, sp = 6.283 * RND[0, k] + 0.25 * t * (0.4 + RND[1, k]), 0.4 + 0.6 * RND[2, k]
    r = 0.5 + 1.15 * RND[3, k]
    yy = GROUND + (RND[1, k] * 3.6 + 0.22 * sp * t) % 3.6
    x, y, _ = project(np.stack([r * np.cos(a), yy, r * np.sin(a)], -1))
    tw = np.clip(np.sin(2.1 * t * sp + 6.3 * RND[2, k]), 0, 1) ** 2
    show = smooth(2.2, 3.8, t) * (1 - smooth(SECONDS - 1.6, SECONDS - 0.3, t)) * np.sin(np.pi * np.clip((yy - GROUND) / 3.6, 0, 1))
    img += stamp(x, y, np.where(RND[3, k] > 0.6, ord("*"), ord("+")), f32(GOLD) * (1.9 * tw * show)[:, None])

    out = 255 * (1 - np.exp(-img / 190))
    small = Image.fromarray(out.astype(np.uint8)).resize((W // 4, H // 4), Image.BOX)
    for radius, gain in ((2, 0.55), (9, 0.45)):                                 # แสงฟุ้ง
        out += gain * np.asarray(small.filter(ImageFilter.GaussianBlur(radius)).resize((W, H), Image.BILINEAR), f32)
    out *= 1 - smooth(SECONDS - 0.6, SECONDS - 0.05, t)
    return np.clip(out, 0, 255).astype(np.uint8)


def frame(f):
    return render(f / FPS)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        Image.fromarray(render(float(sys.argv[1]))).save("clover.png")
    else:
        import multiprocessing as mp
        import imageio.v2 as imageio
        total = FPS * SECONDS
        with mp.Pool() as pool, imageio.get_writer("clover.mp4", fps=FPS, quality=None, bitrate="8M",
                                                   macro_block_size=4) as out:
            for f, im in enumerate(pool.imap(frame, range(total), chunksize=4)):
                out.append_data(im)
                print(f"\rframe {f + 1}/{total}", end="")
