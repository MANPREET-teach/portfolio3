#!/usr/bin/env python3
"""Builds the intro's figure layer from ONE full-body photo without MediaPipe."""
import argparse, json, os, subprocess, sys, tempfile
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--box", required=True, help="x0,y0,x1,y1 pixels around the person")
ap.add_argument("--out", default=".")
ap.add_argument("--width", type=int, default=360)
ap.add_argument("--height", type=int, default=800)
ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--seconds", type=float, default=5.0)
ap.add_argument("--light", default="left", choices=["left", "right"])
ap.add_argument("--rim", type=float, default=0.9)
ap.add_argument("--contrast", type=float, default=1.45)
ap.add_argument("--source", default="own photo")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

# ---------- 1) crop the person and work at a fixed height ----------
im = cv2.imread(a.input)
if im is None: sys.exit("cannot read image")
x0, y0, x1, y1 = [int(v) for v in a.box.split(",")]
crop = im[y0:y1, x0:x1]
WH = 1400
work = cv2.resize(crop, (crop.shape[1] * WH // crop.shape[0], WH), interpolation=cv2.INTER_AREA)
h, w = work.shape[:2]

# ---------- 2) Background removal using GrabCut (No MediaPipe) ----------
mask = np.zeros((h, w), np.uint8)
bgdModel = np.zeros((1, 65), np.float64)
fgdModel = np.zeros((1, 65), np.float64)
# Assuming the person is roughly in the center
rect = (int(w*0.1), int(h*0.1), int(w*0.8), int(h*0.8))
cv2.grabCut(work, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
alpha = np.where((mask == 2) | (mask == 0), 0.0, 1.0).astype(np.float32)

# Clean up the mask
alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
alpha = cv2.GaussianBlur(alpha, (0, 0), 2.2)

# Fake landmarks (Center, Shoulders, Hips) for the visual effect
pts = np.array([
    [w/2, h*0.2, 1.0], [w*0.4, h*0.2, 1.0], [w*0.6, h*0.2, 1.0], 
    [w*0.4, h*0.4, 1.0], [w*0.6, h*0.4, 1.0],
    [w*0.4, h*0.6, 1.0], [w*0.6, h*0.6, 1.0],
    [w/2, h*0.6, 1.0]
], np.float32)
# Pad to 34 points
while len(pts) < 34:
    pts = np.vstack([pts, [w/2, h*0.6, 1.0]])

# ---------- 3) tight crop ----------
ys, xs = np.where(alpha > 0.5)
if len(ys) > 0:
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
else:
    bx0, bx1, by0, by1 = 0, w, 0, h

ow, oh = a.width, a.height
pad_y = 0.05 * (by1 - by0) if by1 > by0 else 10
fh = (by1 - by0) + 2 * pad_y
fw = fh * ow / oh
cx = (bx0 + bx1) / 2
if fw < (bx1 - bx0) * 1.12: fw = (bx1 - bx0) * 1.12; fh = fw * oh / ow
ox, oy = cx - fw / 2, by0 - pad_y
S = ow / fw
M0 = np.array([[S, 0, -ox * S], [0, S, -oy * S]], np.float32)
def to_out(img, interp=cv2.INTER_AREA):
    return cv2.warpAffine(img, M0, (ow, oh), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
gray = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(6, 12)).apply((gray * 255).astype(np.uint8)).astype(np.float32) / 255
g_o, a_o = to_out(gray), to_out(alpha)

pts = np.array([[x * S - ox * S, y * S - oy * S, v] for x, y, v in pts], np.float32)

# ---------- 4) low-key grade ----------
yy, xx = np.mgrid[0:oh, 0:ow].astype(np.float32)
xn, yn = xx / ow, yy / oh
side = (1 - xn) if a.light == "left" else xn
key = np.clip(0.18 + 1.0 * side ** 1.2, 0, 1.2) * (1.05 - 0.4 * yn)
lit = np.clip(g_o * 1.15, 0, 1) ** a.contrast * key
lit = np.clip((lit - 0.04) / 0.80, 0, 1)
inner = np.clip(a_o - cv2.GaussianBlur(a_o, (0, 0), 5.0), 0, 1)
inner = inner / max(inner.max(), 1e-3)
rim_dir = (0.25 + 0.75 * side ** 1.5)
face_boost = np.exp(-(((xn - pts[0, 0] / ow) ** 2) / 0.012 + ((yn - pts[0, 1] / oh) ** 2) / 0.004))
base = np.clip(lit + 0.35 * face_boost * np.clip(g_o, 0, 1), 0, 1) * a_o
base = np.maximum(base, a.rim * inner * rim_dir)
base = np.clip(base, 0, 1)

# ---------- 5) seamless loop ----------
N = int(round(a.seconds * a.fps))
tmp = tempfile.mkdtemp(prefix="bodybuild_")
foot = np.array([ow / 2, oh * 0.98], np.float32)
track = []
for i in range(N):
    t = i / N
    s = 1 + 0.006 * np.sin(2 * np.pi * t)
    dx = 2.6 * np.sin(2 * np.pi * t + 0.6)
    dy = 0.0
    M = np.array([[s, 0, foot[0] - s * foot[0] + dx], [0, s, foot[1] - s * foot[1] + dy]], np.float32)
    frame = cv2.warpAffine(base, M, (ow, oh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    shimmer = 1 + 0.07 * np.sin(2 * np.pi * 2 * t)
    rim_f = cv2.warpAffine(a.rim * inner * rim_dir, M, (ow, oh), flags=cv2.INTER_LINEAR)
    frame = np.clip(np.maximum(frame, 0) + 0.12 * (shimmer - 1) * rim_f, 0, 1)
    cv2.imwrite(os.path.join(tmp, f"{i + 1:04d}.png"), (frame * 255).astype(np.uint8))
    p = pts[:, :2] @ M[:, :2].T + M[:, 2]
    track.append([[round(float(x / ow), 4), round(float(y / oh), 4)] if v > 0.5 and 0 <= x < ow and 0 <= y < oh else None for (x, y), v in zip(p, pts[:, 2])])

src = ["-framerate", str(a.fps), "-i", os.path.join(tmp, "%04d.png")]
subprocess.run(["ffmpeg", "-y", "-v", "error", *src, "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "30", "-pix_fmt", "yuv420p", os.path.join(a.out, "face.webm")], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", *src, "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(a.out, "face.mp4")], check=True)

meta = {"mode": "body", "aspect": round(ow / oh, 4), "mask": 1.35, "fontPx": 4.0}
json.dump({"source": a.source, "fps": a.fps, "crop": f"{a.box}", **meta, "frames": track}, open(os.path.join(a.out, "face-track.json"), "w"), separators=(",", ":"))
print(f"wrote face.webm face.mp4 face-track.json | {N} frames {ow}x{oh} @ {a.fps}fps")