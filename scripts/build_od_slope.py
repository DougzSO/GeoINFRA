"""Mean terrain slope (percent) of every 1 km national cell, from SRTM 3 arc-second tiles.

Reads the CGIAR-CSI GeoTIFF tiles acquired by ``fetch_od_national.py`` (uncompressed int16,
6000 x 6000, 3 arc-second). Slope is computed per tile with central differences on the
tile (dy = 3" of arc on the sphere of the GRS80 mean radius, dx = dy * cos(lat)); voids are
ignored. Every second pixel in each direction is then binned into the 1 km Albers cell, and
the cell value is the mean. Output: ``data/interim/od/slope_mean_pct.npy`` (float32, NaN
where no pixel) and ``slope_count.npy``. Screening product, not a DEM validation.
"""

# ruff: noqa: E501  (long literal messages in manifests and docstrings)

from __future__ import annotations

import struct
import time
import zipfile
from pathlib import Path

import numpy as np
from od_common import COLS, FWD, INTERIM, RAW, ROWS, index

STRIDE = 2
VOID = -32768
R = 6371000.0


def read_tile(zpath: Path) -> tuple[np.ndarray, tuple[float, float, float]]:
    """Return (int16 array, (lon_west, lat_north, step_deg)) of an uncompressed GeoTIFF."""
    with zipfile.ZipFile(zpath) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".tif"))
        buf = z.read(name)
    bo = "<" if buf[:2] == b"II" else ">"
    ifd = struct.unpack(bo + "I", buf[4:8])[0]
    n = struct.unpack(bo + "H", buf[ifd : ifd + 2])[0]
    tags: dict[int, tuple[int, int, int]] = {}
    for k in range(n):
        t, ty, c, v = struct.unpack(
            bo + "HHII", buf[ifd + 2 + 12 * k : ifd + 14 + 12 * k]
        )
        tags[t] = (ty, c, v)

    def values(tag: int) -> list[int]:
        ty, c, v = tags[tag]
        size = {3: 2, 4: 4}[ty]
        fmt = {3: "H", 4: "I"}[ty]
        if c * size <= 4:
            raw = buf[ifd + 2 + 12 * list(tags).index(tag) + 8 :][: c * size]
        else:
            raw = buf[v : v + c * size]
        return list(struct.unpack(bo + fmt * c, raw))

    width, height = values(256)[0], values(257)[0]
    assert values(259)[0] == 1, "compressed TIFF not supported"
    assert values(258)[0] == 16
    offsets, counts = values(273), values(279)
    data = b"".join(buf[o : o + c] for o, c in zip(offsets, counts, strict=True))
    arr = np.frombuffer(data, dtype=bo + "i2").reshape(height, width)
    # ModelTiepoint (33922) and ModelPixelScale (33550), doubles
    ty, c, v = tags[33550]
    sx, sy, _ = struct.unpack(bo + "ddd", buf[v : v + 24])
    ty, c, v = tags[33922]
    _, _, _, tx, ty_, _ = struct.unpack(bo + "dddddd", buf[v : v + 48])
    return arr.astype(np.int16), (tx, ty_, sx)


def slope_pct(z: np.ndarray, lat_north: float, step: float) -> np.ndarray:
    h, w = z.shape
    zf = z.astype(np.float32)
    zf[z == VOID] = np.nan
    lat = lat_north - (np.arange(h) + 0.5) * step
    dy = np.float32(np.radians(step) * R)
    dx = (dy * np.cos(np.radians(lat))).astype(np.float32)[:, None]
    gy = np.empty_like(zf)
    gx = np.empty_like(zf)
    gy[1:-1] = (zf[:-2] - zf[2:]) / (2 * dy)
    gy[0], gy[-1] = (zf[0] - zf[1]) / dy, (zf[-2] - zf[-1]) / dy
    gx[:, 1:-1] = (zf[:, 2:] - zf[:, :-2]) / (2 * dx)
    gx[:, 0], gx[:, -1] = (
        (zf[:, 1] - zf[:, 0]) / dx[:, 0],
        (zf[:, -1] - zf[:, -2]) / dx[:, 0],
    )
    return 100 * np.hypot(gx, gy)


def main() -> None:
    t0 = time.time()
    INTERIM.mkdir(parents=True, exist_ok=True)
    total = np.zeros(ROWS * COLS, np.float64)
    count = np.zeros(ROWS * COLS, np.int32)
    tiles = sorted((RAW / "srtm").glob("srtm_*.zip"))
    for zpath in tiles:
        z, (lon_w, lat_n, step) = read_tile(zpath)
        s = slope_pct(z, lat_n, step)[::STRIDE, ::STRIDE]
        h, w = s.shape
        lon = lon_w + (np.arange(w) * STRIDE + 0.5 * STRIDE) * step
        lat = lat_n - (np.arange(h) * STRIDE + 0.5 * STRIDE) * step
        lon2, lat2 = np.meshgrid(lon, lat)
        x, y = FWD.transform(lon2.ravel(), lat2.ravel())
        row, col, ok = index(x, y)
        v = s.ravel()
        ok &= np.isfinite(v)
        flat = row[ok] * COLS + col[ok]
        total += np.bincount(flat, weights=v[ok], minlength=ROWS * COLS)
        count += np.bincount(flat, minlength=ROWS * COLS).astype(np.int32)
        print(f"{zpath.name} ok ({time.time() - t0:.0f}s)", flush=True)
    mean = np.full(ROWS * COLS, np.nan, np.float32)
    has = count > 0
    mean[has] = (total[has] / count[has]).astype(np.float32)
    np.save(INTERIM / "slope_mean_pct.npy", mean.reshape(ROWS, COLS))
    np.save(INTERIM / "slope_count.npy", count.reshape(ROWS, COLS))
    print(
        f"tiles {len(tiles)}, cells with data {int(has.sum())}, seconds {time.time() - t0:.0f}"
    )


if __name__ == "__main__":
    main()
