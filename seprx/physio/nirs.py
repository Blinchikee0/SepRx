r"""Near-infrared spectroscopy: forward diffusion model and inverse estimators.

Forward model - steady-state diffuse reflectance from a semi-infinite
homogeneous medium (Farrell, Patterson & Wilson, Med Phys 1992):

    R(rho) = 1/(4 pi) [ z0 (mu_eff + 1/r1) e^{-mu_eff r1} / r1^2
                       + (z0 + 2 zb)(mu_eff + 1/r2) e^{-mu_eff r2} / r2^2 ]

    z0 = 1/(mu_a + mu_s'),  mu_eff = sqrt(3 mu_a (mu_a + mu_s')),
    zb = 2 A D,  D = 1 / (3 (mu_a + mu_s')),  r1,2 = sqrt((z0 or z0+2zb)^2 + rho^2)

Inverse 1 - spatially resolved spectroscopy (SRS, Suzuki et al. 1999;
Matcher et al. 1995).  For rho >> 1/mu_eff the attenuation A = -log10 R obeys

    dA/drho ~ (1/ln10) ( sqrt(3 mu_a mu_s') + 2/rho )
    =>  k mu_a(λ) = (ln10 dA/drho - 2/rho)^2 / (3 (1 - h λ)),   mu_s' = k (1 - h λ)

so the tissue oxygenation index StO2 = c_HbO2 / (c_HbO2 + c_HHb) is
independent of the unknown scattering scale k.

Inverse 2 - modified Beer-Lambert law (MBLL) for *changes* with a
differential path-length factor (DPF):

    ΔOD(λ) = (ε_HbO2(λ) Δc_HbO2 + ε_HHb(λ) Δc_HHb) · rho · DPF(λ)

Extinction coefficients: S. Prahl, OMLC tabulation (cm^-1 / M, base-10).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np

LN10 = np.log(10.0)

# molar extinction (cm^-1 M^-1, decadic): (HbO2, HHb)
EXTINCTION: Dict[int, Tuple[float, float]] = {
    760: (586.0, 1548.52),
    850: (1058.0, 691.32),
}
# pure water absorption (cm^-1), approximate
MUA_WATER: Dict[int, float] = {760: 0.0257, 850: 0.0430}

SRS_H = 6.3e-4   # 1/nm, scattering slope used by SRS (Matcher 1995)


@dataclass(frozen=True)
class TissueOptics:
    sto2: float = 0.75          # tissue saturation
    thb_uM: float = 80.0        # total haemoglobin, micromolar
    water_frac: float = 0.70
    mus_a: float = 8.0          # mu_s' at 800 nm, cm^-1
    mus_b: float = 1.2          # scattering power
    melanin_mua: float = 0.0    # extra epidermal absorption (cm^-1), skin-tone bias proxy
    n_tissue: float = 1.4

    def mua(self, wl: int) -> float:
        e_o, e_d = EXTINCTION[wl]
        c = self.thb_uM * 1e-6
        hb = LN10 * (e_o * c * self.sto2 + e_d * c * (1.0 - self.sto2))
        mel = self.melanin_mua * (wl / 760.0) ** -3.5
        return hb + self.water_frac * MUA_WATER[wl] + mel

    def musp(self, wl: int) -> float:
        return self.mus_a * (wl / 800.0) ** (-self.mus_b)


def _boundary_A(n: float) -> float:
    rd = -1.440 / n**2 + 0.710 / n + 0.668 + 0.0636 * n
    return (1.0 + rd) / (1.0 - rd)


def farrell_reflectance(rho_cm: np.ndarray, mua: float, musp: float, n: float = 1.4) -> np.ndarray:
    rho = np.asarray(rho_cm, dtype=float)
    mut = mua + musp
    z0 = 1.0 / mut
    D = 1.0 / (3.0 * mut)
    zb = 2.0 * _boundary_A(n) * D
    mueff = np.sqrt(3.0 * mua * mut)
    r1 = np.sqrt(z0**2 + rho**2)
    r2 = np.sqrt((z0 + 2 * zb) ** 2 + rho**2)
    t1 = z0 * (mueff + 1 / r1) * np.exp(-mueff * r1) / r1**2
    t2 = (z0 + 2 * zb) * (mueff + 1 / r2) * np.exp(-mueff * r2) / r2**2
    return (t1 + t2) / (4.0 * np.pi)


def green_semi_infinite(pts: np.ndarray, src_xy: Tuple[float, float], mua: float, musp: float,
                        n: float = 1.4) -> np.ndarray:
    """CW diffusion Green's function in a semi-infinite medium (extrapolated boundary).

    Isotropic source at depth z0 = 1/mu_s' under the surface point src_xy, image source at
    -(z0 + 2 zb).  pts: (..., 3) array of (x, y, z) in cm with z >= 0 pointing into tissue.
    """
    mut = mua + musp
    D = 1.0 / (3.0 * mut)
    z0 = 1.0 / mut
    zb = 2.0 * _boundary_A(n) * D
    mueff = np.sqrt(mua / D)
    dx = pts[..., 0] - src_xy[0]
    dy = pts[..., 1] - src_xy[1]
    r1 = np.sqrt(dx**2 + dy**2 + (pts[..., 2] - z0) ** 2) + 1e-6
    r2 = np.sqrt(dx**2 + dy**2 + (pts[..., 2] + z0 + 2 * zb) ** 2) + 1e-6
    return (np.exp(-mueff * r1) / r1 - np.exp(-mueff * r2) / r2) / (4 * np.pi * D)


def pmdf(pts: np.ndarray, rho_cm: float, mua: float, musp: float, n: float = 1.4) -> np.ndarray:
    """Photon measurement density function (sensitivity of -ln R to a local absorption change).

    By reciprocity PMDF(r) ∝ G(r; source) · G(r; detector) - the classic 'banana'.
    Normalised to unit integral over the supplied grid.
    """
    s = green_semi_infinite(pts, (0.0, 0.0), mua, musp, n) * green_semi_infinite(pts, (rho_cm, 0.0), mua, musp, n)
    s = np.clip(s, 0, None)
    return s / s.sum()


def depth_profile(rho_cm: float, mua: float = 0.2, musp: float = 8.0, z_max: float = 3.0, dz: float = 0.025,
                  half_width: float = 2.0, dxy: float = 0.1) -> Tuple[np.ndarray, np.ndarray]:
    """Fraction of the PMDF per depth slice (integrated over x, y)."""
    x = np.arange(-1.0, rho_cm + 1.0 + 1e-9, dxy)
    y = np.arange(-half_width, half_width + 1e-9, dxy)
    z = np.arange(dz / 2, z_max, dz)
    X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
    P = pmdf(np.stack([X, Y, Z], -1), rho_cm, mua, musp)
    return z, P.sum(axis=(0, 1))


@dataclass(frozen=True)
class OptodeGeometry:
    rho1_cm: float = 1.5
    rho2_cm: float = 3.0
    wavelengths: Tuple[int, int] = (760, 850)


def detector_intensities(tissue: TissueOptics, geom: OptodeGeometry = OptodeGeometry(),
                         source_mw: float = 10.0, det_area_cm2: float = 0.07,
                         responsivity: float = 0.5) -> np.ndarray:
    """Photocurrent (nA) array of shape (n_wavelengths, 2 detectors)."""
    out = np.empty((len(geom.wavelengths), 2))
    rhos = np.array([geom.rho1_cm, geom.rho2_cm])
    for i, wl in enumerate(geom.wavelengths):
        R = farrell_reflectance(rhos, tissue.mua(wl), tissue.musp(wl), tissue.n_tissue)
        out[i] = source_mw * 1e-3 * R * det_area_cm2 * responsivity * 1e9
    return out


def add_detector_noise(I_nA: np.ndarray, rng: np.random.Generator, bandwidth_hz: float = 10.0,
                       dark_nA: float = 1e-3, rel_noise: float = 2e-3) -> np.ndarray:
    """Shot noise + dark-current noise + multiplicative (LED drift / coupling) noise."""
    q = 1.602e-19
    shot = np.sqrt(2 * q * (I_nA * 1e-9 + dark_nA * 1e-9) * bandwidth_hz) * 1e9
    return I_nA * (1 + rel_noise * rng.standard_normal(I_nA.shape)) + shot * rng.standard_normal(I_nA.shape)


def srs_sto2(I_nA: np.ndarray, geom: OptodeGeometry = OptodeGeometry(),
             h: float = SRS_H) -> Tuple[float, np.ndarray]:
    """Spatially-resolved spectroscopy estimate of StO2 from a (n_wl, 2) intensity array.

    Returns (StO2, k*[c_HbO2, c_HHb]) - concentrations up to the unknown scattering scale k.
    """
    I = np.maximum(np.asarray(I_nA, float), 1e-12)
    A = -np.log10(I)                                  # attenuation up to a constant
    drho = geom.rho2_cm - geom.rho1_cm
    rho_bar = 0.5 * (geom.rho1_cm + geom.rho2_cm)
    kmua = np.empty(len(geom.wavelengths))
    for i, wl in enumerate(geom.wavelengths):
        slope = (A[i, 1] - A[i, 0]) / drho
        kmua[i] = (LN10 * slope - 2.0 / rho_bar) ** 2 / (3.0 * (1.0 - h * wl))
    E = LN10 * np.array([EXTINCTION[wl] for wl in geom.wavelengths])  # (n_wl, 2)
    c = np.linalg.solve(E, kmua) if E.shape[0] == 2 else np.linalg.lstsq(E, kmua, rcond=None)[0]
    c = np.maximum(c, 1e-12)
    return float(c[0] / c.sum()), c


def srs_sto2_many(I: np.ndarray, geom: OptodeGeometry = OptodeGeometry(), h: float = SRS_H) -> np.ndarray:
    """srs_sto2 for a whole series, I of shape (n, n_wl, 2)."""
    A = -np.log10(np.maximum(np.asarray(I, float), 1e-12))
    slope = (A[:, :, 1] - A[:, :, 0]) / (geom.rho2_cm - geom.rho1_cm)
    rho_bar = 0.5 * (geom.rho1_cm + geom.rho2_cm)
    kmua = (LN10 * slope - 2.0 / rho_bar) ** 2 / (3.0 * (1.0 - h * np.array(geom.wavelengths, float)))
    E = LN10 * np.array([EXTINCTION[wl] for wl in geom.wavelengths])
    c = np.maximum(np.linalg.solve(E, kmua.T), 1e-12)
    return c[0] / c.sum(axis=0)


def mbll_changes(dOD: np.ndarray, rho_cm: float, dpf: np.ndarray | float = 4.0,
                 wavelengths: Tuple[int, int] = (760, 850)) -> np.ndarray:
    """ΔOD (n_wl, ...) -> [Δc_HbO2, Δc_HHb] in micromolar via the modified Beer-Lambert law."""
    E = np.array([EXTINCTION[wl] for wl in wavelengths])  # (n_wl, 2)
    L = rho_cm * np.broadcast_to(np.asarray(dpf, float), (len(wavelengths),))
    A = E * L[:, None]
    dOD = np.asarray(dOD, float)
    sol = np.linalg.solve(A, dOD.reshape(len(wavelengths), -1))
    return (sol * 1e6).reshape((2,) + dOD.shape[1:])


@dataclass
class SRSCalibration:
    """Linear correction StO2_true ~ a + b StO2_srs fitted on phantoms / simulations."""
    a: float = 0.0
    b: float = 1.0

    def fit(self, est: np.ndarray, true: np.ndarray) -> "SRSCalibration":
        X = np.c_[np.ones_like(est), est]
        self.a, self.b = np.linalg.lstsq(X, true, rcond=None)[0]
        return self

    def __call__(self, est):
        return self.a + self.b * np.asarray(est)


def simulate_sto2_series(sto2_true: np.ndarray, rng: np.random.Generator, tissue: TissueOptics = TissueOptics(),
                         geom: OptodeGeometry = OptodeGeometry(), calib: SRSCalibration | None = None,
                         **noise_kw) -> np.ndarray:
    """Pass a true StO2 trajectory through optics + detector noise + SRS inversion (vectorised)."""
    s = np.clip(np.asarray(sto2_true, float), 0.0, 1.0)
    rhos = np.array([geom.rho1_cm, geom.rho2_cm])
    I = np.empty((s.size, len(geom.wavelengths), 2))
    c_tot = tissue.thb_uM * 1e-6
    for i, wl in enumerate(geom.wavelengths):
        e_o, e_d = EXTINCTION[wl]
        mua = (LN10 * c_tot * (e_o * s + e_d * (1.0 - s)) + tissue.water_frac * MUA_WATER[wl]
               + tissue.melanin_mua * (wl / 760.0) ** -3.5)
        R = farrell_reflectance(rhos[None, :], mua[:, None], tissue.musp(wl), tissue.n_tissue)
        I[:, i, :] = 10.0 * 1e-3 * R * 0.07 * 0.5 * 1e9
    out = srs_sto2_many(add_detector_noise(I, rng, **noise_kw), geom)
    return calib(out) if calib is not None else out


def fit_default_calibration(tissue: TissueOptics = TissueOptics(), geom: OptodeGeometry = OptodeGeometry()) -> SRSCalibration:
    grid = np.linspace(0.3, 0.95, 27)
    est = np.array([srs_sto2(detector_intensities(TissueOptics(**{**tissue.__dict__, "sto2": s}), geom), geom)[0]
                    for s in grid])
    return SRSCalibration().fit(est, grid)
