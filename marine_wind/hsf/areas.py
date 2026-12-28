"""High Seas Forecast area outlines (lon 0-360 east) and numpy-only grid geometry helpers."""
import numpy as np

AREAS = {
    "pac": [(180, 30), (180, 50), (172, 53), (191.2, 65.7), (191.2, 67), (250, 67), (250, 30)],
    "atl": [(278, 31), (278, 37), (285, 37), (285, 46), (289, 46), (289, 67), (325, 67), (325, 31)],
}
_EDGES = ((-1, 0, 0, 1, 0, 0), (1, 0, 1, 0, 1, 1), (0, -1, 0, 0, 1, 0), (0, 1, 1, 1, 0, 1))


def inside(poly, lon, lat):
    """Even-odd point-in-polygon test on arrays of lon (0-360) and lat."""
    lon, lat, poly = np.asarray(lon, float), np.asarray(lat, float), list(poly)
    out = np.zeros(np.broadcast(lon, lat).shape, bool)
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if y1 != y2:
            out ^= ((y1 > lat) != (y2 > lat)) & (lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1))
    return out


def outline(mask, lats, lons):
    """Pixel-exact closed [lon, lat] corner rings of a cell mask, straight runs merged."""
    mask = np.asarray(mask, bool)
    ny, nx = mask.shape
    dy, dx = lats[1] - lats[0], lons[1] - lons[0]
    m = np.pad(mask, 1)
    nxt = {}
    for dr, dc, r0, c0, r1, c1 in _EDGES:
        rs, cs = np.nonzero(mask & ~m[1 + dr:ny + 1 + dr, 1 + dc:nx + 1 + dc])
        for r, c in zip(rs.tolist(), cs.tolist()):
            nxt.setdefault((r + r0, c + c0), []).append((r + r1, c + c1))
    rings = []
    while nxt:
        start = next(iter(nxt))
        ring, p = [start], nxt[start].pop()
        if not nxt[start]:
            del nxt[start]
        while p != start and p in nxt:
            ring.append(p)
            q = nxt[p].pop()
            if not nxt[p]:
                del nxt[p]
            p = q
        n = len(ring)
        pts = [ring[i] for i in range(n)
               if (ring[i - 1][0] - ring[i][0], ring[i - 1][1] - ring[i][1])
               != (ring[i][0] - ring[(i + 1) % n][0], ring[i][1] - ring[(i + 1) % n][1])]
        pts.append(pts[0])
        rings.append([[round(float(lons[0] + (c - 0.5) * dx), 3),
                       round(float(lats[0] + (r - 0.5) * dy), 3)] for r, c in pts])
    return rings
