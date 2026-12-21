"""Quasi-TEM microstrip field solve using published dimensions in millimetres."""
import sys
sys.path.insert(0, "artifacts/local/rf_solver")
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def capacitance(width, step, clad):
    ground_to_trace = .0994
    thickness = .035
    x = np.arange(-round(1.15 / step), round(1.15 / step) + 1) * step
    y = np.arange(round(1.0 / step) + 1) * step
    x, y = np.meshgrid(x, y)
    narrow = width - .01778 * np.clip((y-ground_to_trace)/thickness, 0, 1)
    signal = (abs(x) <= narrow/2) & (y >= ground_to_trace) & (y <= ground_to_trace + thickness)
    boundary = signal.copy()
    boundary[[0,-1], :] = True
    boundary[:, [0,-1]] = True
    ny,nx = boundary.shape
    eps = np.ones_like(x)
    if clad:
        eps[y < ground_to_trace] = 4.1
        eps[(y >= ground_to_trace) & (y < ground_to_trace + .03048)] = 3.8
        eps[(y >= ground_to_trace) & (y < ground_to_trace+thickness+.01524)
            & (abs(x) < narrow/2+.01524)] = 3.8
    index = np.arange(nx*ny).reshape(ny,nx)
    rhs = signal.astype(float).ravel()
    rows,cols,vals = [index[boundary]], [index[boundary]], [np.ones(boundary.sum())]
    v = ~boundary
    diag = np.zeros_like(x)
    edges = []
    for axis in (0,1):
        for direction in (-1,1):
            other = np.roll(index, direction, axis=axis)
            er = np.roll(eps, direction, axis=axis)
            weight = 2*eps*er/(eps+er)
            diag += weight
            rows.append(index[v])
            cols.append(other[v])
            vals.append(-weight[v])
            exposed = signal & ~np.roll(signal,direction,axis=axis)
            edges.append((other[exposed], er[exposed]))
    rows.append(index[v])
    cols.append(index[v])
    vals.append(diag[v])
    stiffness = coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(nx*ny,nx*ny))
    potential = spsolve(stiffness.tocsr(),rhs)
    return 8.8541878128e-12*sum(np.sum((1-potential[i])*weight) for i,weight in edges)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("width_mm", type=float, nargs="?", default=.16)
    args = parser.parse_args()
    if not .1 <= args.width_mm <= .5:
        parser.error("width must be 0.10 to 0.50 mm for this model")
    for step in (.0025, .00175):
        loaded = capacitance(args.width_mm, step, clad=True)
        unloaded = capacitance(args.width_mm, step, clad=False)
        z = 1 / (299792458 * np.sqrt(loaded * unloaded))
        print(f"{args.width_mm:.3f} mm, grid {step*1000:.2f} um, {z:.2f} ohm")
