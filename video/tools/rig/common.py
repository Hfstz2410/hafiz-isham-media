"""Shared helpers for the Amir rig build: alpha matting, colour decontamination, RGBA compositing, FK.
All coordinates are A4 model space: 1024x1536 px, origin top-left, y down. Angles: + = clockwise on screen."""
import math
import cv2
import numpy as np

def bg_alpha(rgb, bg, lo=10.0, hi=38.0):
    """Alpha from colour distance to a flat background colour (soft ramp lo..hi)."""
    d = np.sqrt(((rgb.astype(np.float32) - np.float32(bg)) ** 2).sum(2))
    return np.clip((d - lo) / (hi - lo), 0, 1)

def decontaminate(rgb, alpha):
    """Edge pixels take the colour of the nearest fully opaque pixel (removes grey/ivory halos)."""
    solid = (alpha >= 0.999).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels(1 - solid, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(solid)
    # label i -> coordinates of the i-th zero pixel (labels are 1-based, in scan order of the zero pixels)
    lut = np.zeros((lab.max() + 1, 3), np.uint8)
    lut[1:len(ys) + 1] = rgb[ys, xs]
    out = rgb.copy()
    edge = (alpha > 0) & (alpha < 0.999)
    out[edge] = lut[lab[edge]]
    return out

def rgba(rgb, a):
    return np.dstack([rgb, np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)])

def over(dst, src):
    """src over dst, both float32 premultiplied RGBA 0..1."""
    return src + dst * (1 - src[..., 3:4])

def premul(img_u8):
    f = img_u8.astype(np.float32) / 255
    f[..., :3] *= f[..., 3:4]
    return f

def unpremul_u8(f):
    a = f[..., 3:4]
    rgb = np.where(a > 1e-4, f[..., :3] / np.maximum(a, 1e-4), 0)
    return np.clip(np.dstack([rgb, a]) * 255 + 0.5, 0, 255).astype(np.uint8)

def rot_about(px, py, deg):
    """2x3 affine for a clockwise-on-screen rotation by deg about (px,py) in y-down coordinates."""
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    # clockwise on screen with y down == standard rotation matrix [[c,-s],[s,c]]
    return np.array([[c, -s, px - c * px + s * py], [s, c, py - s * px - c * py]], np.float64)

def compose(A, B):
    """A after B (apply B first)."""
    A3 = np.vstack([A, [0, 0, 1]]); B3 = np.vstack([B, [0, 0, 1]])
    return (A3 @ B3)[:2]

def apply_pt(M, x, y):
    return (M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2])

def refine_alpha(rgb, F, bg, rough):
    """Alpha by projecting (I-B) onto (F-B), F = decontaminated foreground colour."""
    I = rgb.astype(np.float32); Fb = F.astype(np.float32) - np.float32(bg); Ib = I - np.float32(bg)
    den = (Fb ** 2).sum(2)
    a = np.where(den > 400, (Ib * Fb).sum(2) / np.maximum(den, 1), rough)
    a = np.clip(a, 0, 1)
    d = np.sqrt((Ib ** 2).sum(2))
    a[d < 4] = 0
    a[rough >= 0.999] = 1
    return a
