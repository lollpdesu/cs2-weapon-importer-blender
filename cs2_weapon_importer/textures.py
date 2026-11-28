"""Decode CS2 textures once into PNG files in the add-on's cache folder and load them as Blender images.

Texture file names in the game carry a content hash (e.g. ak47_default_color_psd_5b66a23b.vtex), so a
cached PNG never goes stale: a CS2 update that changes a texture also changes its name.

Channel layouts of the csgo_weapon shader:
  g_tColor      RGB base color (alpha is a paint mask, not opacity)
  g_tMetalness  R roughness, G metalness
  g_tNormal     R/G = hemi-octahedral tangent-space normal, decoded here to a regular RGB normal map
"""

import os
import struct
import zlib

import bpy
import numpy as np

from . import cs2data as cd

ADDON_ID = __package__


def cache_dir(sub="textures"):
    try:
        path = bpy.utils.extension_path_user(ADDON_ID, path=sub, create=True)
    except Exception:
        path = os.path.join(bpy.utils.user_resource('CONFIG'), "cs2_weapon_importer", sub)
        os.makedirs(path, exist_ok=True)
    return path


def png_bytes(arr):
    """uint8 array (h, w) / (h, w, 3) / (h, w, 4), top row first -> PNG file bytes."""
    arr = np.ascontiguousarray(arr, np.uint8)
    if arr.ndim == 2:
        arr = arr[..., None]
    h, w, c = arr.shape
    ctype = {1: 0, 2: 4, 3: 2, 4: 6}[c]
    rows = np.empty((h, w * c + 1), np.uint8)
    rows[:, 0] = 0
    rows[:, 1:] = arr.reshape(h, w * c)

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows.tobytes(), 3)) + chunk(b"IEND", b""))


def write_png(arr, path):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(png_bytes(arr))
    os.replace(tmp, path)


def _vtex_c(path):
    return path if path.endswith("_c") else path + "_c"


def decode(game, vtex):
    """(rgba uint8 array top row first, info) of a game texture."""
    raw = game.read(_vtex_c(vtex))
    if raw is None:
        raise FileNotFoundError(vtex)
    return cd.read_texture(raw)


def _convert(arr, kind):
    if kind == "normal":
        # hemi-octahedral encoding (HemiOctIsoRoughness_RG_B); the result is green-up like Blender's
        r = arr[..., 0].astype(np.float32) / 255.0
        g = arr[..., 1].astype(np.float32) / 255.0
        n = np.stack([r + g - 1.0, r - g, np.zeros_like(r)], -1)
        n[..., 2] = 1.0 - np.abs(n[..., 0]) - np.abs(n[..., 1])
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
        return np.round((n * 0.5 + 0.5) * 255.0).astype(np.uint8)
    if kind == "rgba":
        return arr
    return arr[..., :3]                           # color / data: alpha is not opacity


def cached_file(game, vtex, kind):
    """Path of the cached PNG for a game texture, decoding it if needed."""
    base = _vtex_c(vtex).rsplit("/", 1)[-1][:-len(".vtex_c")]
    path = os.path.join(cache_dir(), "%s_%s.png" % (base, kind))
    if not os.path.isfile(path):
        arr, _info = decode(game, vtex)
        write_png(_convert(arr, kind), path)
    return path


def load_image(game, vtex, kind="color"):
    """Blender image for a game texture. kind: color (sRGB), data / normal (Non-Color), rgba (sRGB)."""
    path = cached_file(game, vtex, kind)
    img = bpy.data.images.load(path, check_existing=True)
    try:
        img.colorspace_settings.name = "sRGB" if kind in ("color", "rgba") else "Non-Color"
    except TypeError:
        pass
    if kind == "color":
        img.alpha_mode = 'NONE'
    return img


def icon_file(game, vtex):
    """Cached PNG of a panorama image (stored in the game as an embedded PNG or as a regular texture)."""
    base = _vtex_c(vtex).rsplit("/", 1)[-1][:-len(".vtex_c")]
    path = os.path.join(cache_dir("icons"), base + ".png")
    if not os.path.isfile(path):
        raw = game.read(_vtex_c(vtex))
        if raw is None:
            return None
        emb = cd.embedded_image(raw)
        if emb is not None and emb[0] == ".png":
            with open(path + ".tmp", "wb") as f:
                f.write(emb[1])
            os.replace(path + ".tmp", path)
        else:
            arr, _info = cd.read_texture(raw)
            write_png(arr, path)
    return path
