"""Compare the Dialume right plate infill with a local linear elastic model.

Uses the final STL. This does not model FDM anisotropy, fatigue, the rubber,
the PCB or the rest of the keyboard. Forces are unit load cases, not keystrokes.
"""
from itertools import product
import sys

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
import shapely as sh

CORNERS = np.array(list(product((0, 1), repeat=3)))


def stiffness(h, young=2000., nu=.35):
    """Trilinear brick, engineering shear strains, 2x2x2 Gauss integration."""
    c = np.eye(6) * young / (2 * (1 + nu))
    c[:3, :3] *= 2
    c[:3, :3] += nu * young / ((1 + nu) * (1 - 2 * nu))
    k = np.zeros((24, 24))
    signs = 2 * CORNERS - 1
    for t in signs / np.sqrt(3):
        d = np.empty((8, 3))
        for a in range(3):
            b, e = (a + 1) % 3, (a + 2) % 3
            d[:, a] = signs[:, a] * (1 + t[b]*signs[:, b]) * (1 + t[e]*signs[:, e]) / (4*h[a])
        strain = np.zeros((6, 24))
        for a in range(3):
            b, e = (a + 1) % 3, (a + 2) % 3
            strain[a, a::3] = d[:, a]
            strain[a+3, b::3], strain[a+3, e::3] = d[:, e], d[:, b]
        k += strain.T @ c @ strain * np.prod(h) / 8
    assert (np.linalg.eigvalsh(k) < 1.e-7).sum() == 6
    return k


def compare(outline, h, xmax, ymax):
    # Anchor the grid at the two clamped cuts to keep both on node planes.
    nx, ny, nz = np.rint(np.array([xmax+11.85, ymax, 1.5]) / h).astype(int)
    origin = np.array([xmax-nx*h[0], 0, 3.5])
    xy = np.indices((nx, ny)).reshape(2, -1).T
    centers = origin[:2] + (xy+.5)*h[:2]
    xy = xy[sh.contains_xy(outline, *centers.T)]
    cells = np.vstack([np.c_[xy, np.full(len(xy), k)] for k in range(nz)])
    nodes, idx = np.unique((cells[:, None, :]+CORNERS).reshape(-1, 3), axis=0, return_inverse=True)
    idx = idx.reshape(-1, 8)
    assert all(np.any(nodes[:, i] == n) for i, n in enumerate((nx, ny)))
    free = np.repeat((nodes[:, 0] < nx) & (nodes[:, 1] < ny), 3)
    dofs = (3*idx[:, :, None] + np.arange(3)).reshape(-1, 24).astype('i')
    kel = stiffness(h)
    k = sp.coo_matrix((np.tile(kel.ravel(), len(cells)),
                       (np.repeat(dofs, 24, axis=1).ravel(), np.tile(dofs, (1, 24)).ravel())),
                      shape=(len(free),)*2).tocsc()
    k.eliminate_zeros()
    f = np.zeros((len(free), 4))
    for i, y in enumerate((12, 40.5)):
        # Separate vertical force and roll couple on each underside annulus.
        dx, dy = (origin[:2] + (cells[:, :2]+.5)*h[:2] - [-8.85, y]).T
        r = np.hypot(dx, dy)
        ok = (cells[:, 2] == 0) & (r >= 1.5) & (r <= 2.5)
        face = idx[ok][:, CORNERS[:, 2] == 0]
        basis = np.array([np.ones(ok.sum()), dx[ok], dy[ok]])
        weights = basis.T @ np.linalg.inv(basis @ basis.T)
        assert np.allclose(basis @ weights, np.eye(3))
        for j in range(2):
            np.add.at(f[:, 2*i+j], 3*face+2, weights[:, j, None]/4)
    a = k[free][:, free]
    del k
    u = splu(a, permc_spec='MMD_AT_PLUS_A').solve(f[free])
    assert np.max(abs(a @ u-f[free])) < 1e-6
    response = f[free].T @ u
    assert np.allclose(response, response.T)
    for i in (0, 2):
        yield (response[i, i], abs(np.degrees(response[i, i+1])), np.degrees(response[i+1, i+1]))


if __name__ == '__main__':
    from mx_flex import outline
    shape = outline('right',False)
    linked = outline('right',False,bridge=True)
    variants = {'separate':shape,'bridge':linked}
    if '--strips' in sys.argv:
        # Compare the earlier crossbar concepts on the present outer profile.
        plain = linked - sh.box(-3.65, 0, 24.35, 54)
        one = plain | sh.box(-4.45, 20, 25.15, 28.25)
        variants.update(one=one,two=one | sh.box(-4.45, 0, 25.15, 3.75))
    setup = (np.array([.4, .5, .375]), 24.35, 54)
    if "--extended" in sys.argv:
        setup = (np.array([.4, .5, .375]), 32.35, 60)
    print('variant / rear and middle supports: mm/N, tilt deg/N, twist deg/(N mm)')
    for name, contour in variants.items():
        print(name, [np.round(row, 5).tolist() for row in compare(contour, *setup)], flush=True)
