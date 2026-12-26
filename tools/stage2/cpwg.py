import numpy as np

def solve_cpwg(w, g, h=1.6, er=4.3, dx=0.02, xmax=None, yair=4.0):
    if xmax is None: xmax = w/2 + g + 1.8
    nx = int(round(xmax/dx))+1
    ny = int(round((h+yair)/dx))+1
    iy0 = int(round(yair/dx))
    iyh = ny-1
    V = np.zeros((ny, nx)); fixed = np.zeros((ny, nx), dtype=bool)
    V[iyh, :] = 0.0; fixed[iyh, :] = True          # bottom ground
    ix_w = int(round((w/2)/dx)); ix_g = int(round((w/2+g)/dx))
    V[iy0, 0:ix_w+1] = 1.0; fixed[iy0, 0:ix_w+1] = True   # centre trace
    V[iy0, ix_g:] = 0.0; fixed[iy0, ix_g:] = True         # coplanar ground
    V[:, -1] = 0.0; fixed[:, -1] = True                   # ground extends right
    # top row (i=0) is open air: Neumann (no fixed), left column x=0 symmetry: Neumann
    eps = np.ones((ny, nx)); eps[iy0+1:, :] = er
    eu = 0.5*(eps[1:-1,1:-1]+eps[:-2,1:-1]); eu[0,:] = 0.0   # open top
    ed = 0.5*(eps[1:-1,1:-1]+eps[2:,1:-1])
    el = 0.5*(eps[1:-1,1:-1]+eps[1:-1,:-2]); el[:,0] = 0.0   # symmetry at x=0
    er_ = 0.5*(eps[1:-1,1:-1]+eps[1:-1,2:])
    diag = eu+ed+el+er_
    free = ~fixed[1:-1,1:-1]
    b = np.zeros_like(diag)
    b += eu*V[:-2,1:-1]*(fixed[:-2,1:-1]) + ed*V[2:,1:-1]*(fixed[2:,1:-1]) \
       + el*V[1:-1,:-2]*(fixed[1:-1,:-2]) + er_*V[1:-1,2:]*(fixed[1:-1,2:])
    b *= free
    x = V[1:-1,1:-1].copy()*free
    def A(x):
        y = diag*x
        y[1:,:] -= eu[1:,:]*x[:-1,:]
        y[:-1,:] -= ed[:-1,:]*x[1:,:]
        y[:,1:] -= el[:,1:]*x[:,:-1]
        y[:,:-1] -= er_[:,:-1]*x[:,1:]
        return y*free
    r = (b - A(x))*free
    z = r/np.where(diag>0, diag, 1.0)
    p = z.copy(); rz = np.sum(r*z)
    for it in range(20000):
        Ap = A(p)
        alpha = rz/np.sum(p*Ap)
        x += alpha*p
        r -= alpha*Ap
        if np.sqrt(np.sum(r*r)) < 1e-11: break
        z = r/np.where(diag>0, diag, 1.0)
        rz_new = np.sum(r*z)
        p = z + (rz_new/rz)*p
        rz = rz_new
    V[1:-1,1:-1] = x
    ex = (V[1:-1, 2:] - V[1:-1, 1:-1])/dx
    ey = (V[2:, 1:-1] - V[1:-1, 1:-1])/dx
    eh = 0.5*(eps[1:-1,1:-1] + eps[1:-1,2:])
    ev = 0.5*(eps[1:-1,1:-1] + eps[2:,1:-1])
    energy = np.sum(eh*ex*ex + ev*ey*ey)*dx*dx
    eps0 = 8.8541878128e-12
    return 2*energy*eps0, it

def z0(w,g,h=1.6,er=4.3):
    C0,_ = solve_cpwg(w,g,h=h,er=1.0)
    Ce,_ = solve_cpwg(w,g,h=h,er=er)
    c = 299792458.0
    Z = 1.0/(c*np.sqrt(C0*Ce))
    return Z, Ce/C0

if __name__ == "__main__":
    for w,g in [(0.6,0.2),(0.8,0.2),(0.8,0.25),(1.0,0.2),(1.0,0.25),(1.0,0.3),(1.2,0.25),(1.2,0.3),(1.4,0.3),(1.5,0.3),(1.0,0.5),(1.2,0.5),(1.5,0.5)]:
        Z,ee = z0(w,g)
        print(f"w={w:.2f} g={g:.2f} -> Z0={Z:.1f} ohm, eps_eff={ee:.2f}", flush=True)
