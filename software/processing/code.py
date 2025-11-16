from __future__ import annotations
import math
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ===========================
# ===== USER SETTINGS =======
# ===========================
MODE = "CALIBRATION"          # "CALIBRATION" or "MEASUREMENT"

# Files and paths
INPUT_CSV = r"Rheometer-5000cst-Recording1.csv"
K_FILE = Path("k_value.txt")          # saved/loaded when calibrating or measuring
F_SCALE_FILE = Path("force_scale.txt")# saved/loaded force-scale (stress correction)
OUTPUT_DIR = Path(".")                # where processed_*.csv will be saved

# Geometry and mechanics
R_ARM = 0.03                  # [m] radius from axis to load-cell contact point
D = 0.023                     # [m] vane diameter
H = 0.020                     # [m] vane height
D_C = 0.045                   # [m] cup inner diameter
G_TO_N = 9.80665 / 1000       # grams → Newtons

# Calibration reference fluid (for silicone 5000 cSt @ ~25 °C)
NU_REF = 5000e-6              # [m^2/s]
RHO_REF = 970.0               # [kg/m^3]

# If you want to override k instead of reading k_value.txt in MEASUREMENT mode, set OVERRIDE_K to a float
# If left as None, the code will try to read K_FILE, then fall back to k_geom from D and D_C
OVERRIDE_K = None             # e.g., 2.708 or None

# Plot options
ANNOTATE_YIELD = True         # draw a dashed τ_yield line on plots

# ===========================
# ===== CORE UTILITIES ======
# ===========================
def geometry_factor_G(d: float, h: float) -> float:
    """Wide-gap vane geometry factor: τ = T / G."""
    return (math.pi * d**3 * h / 2.0) * (1.0 + d / (3.0 * h))

def shear_rate_factor_k(d: float, d_c: float) -> float:
    """Finite-gap Couette factor for a rough cylinder (4-blade vane ≈ rough rotor).
       γ̇ = k * ω, with k = 2 Rc^2 / (Rc^2 - R^2)."""
    if d_c <= d:
        raise ValueError("Cup inner diameter D_C must be larger than vane diameter D.")
    R = d/2.0
    Rc = d_c/2.0
    return 2.0 * Rc**2 / (Rc**2 - R**2)

def load_csv(path: Path | str) -> pd.DataFrame:
    df = pd.read_csv(path)
    needed = {"time_s", "rpm", "loadcell_g"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {sorted(missing)}")
    # ensure numeric
    df = df.copy()
    for c in ["time_s", "rpm", "loadcell_g"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["time_s", "rpm", "loadcell_g"]).reset_index(drop=True)
    return df

def to_kinematics(df: pd.DataFrame, r_arm: float, force_scale: float = 1.0) -> pd.DataFrame:
    """Add force, torque, omega. 'force_scale' rescales grams→Newtons (post-calibration fix)."""
    F = df["loadcell_g"].to_numpy() * G_TO_N * force_scale
    T = F * r_arm
    omega = df["rpm"].to_numpy() * 2.0 * math.pi / 60.0
    out = df.copy()
    out["force_N"] = F
    out["torque_Nm"] = T
    out["omega_rad_s"] = omega
    return out

def regression_through_origin(x: np.ndarray, y: np.ndarray) -> float:
    """Least-squares slope with intercept fixed at zero."""
    num = float(np.dot(x, y))
    den = float(np.dot(x, x))
    if den == 0.0:
        return float("nan")
    return num / den

# ===========================
# ===== CALIBRATION MODE ====
# ===========================
def run_calibration(df: pd.DataFrame, d: float, h: float, d_c: float, r_arm: float,
                    mu_ref: float, save_k_path: Path, save_fscale_path: Path) -> tuple[float, float]:
    """
    Fit k in τ = μ_ref * (k * ω) from raw (unscaled) data, compute force-scale correction:
      F_SCALE = (μ_ref * k_geom) / slope_measured
    Save k_corr = k_fit * F_SCALE to k_value.txt, and F_SCALE to force_scale.txt.
    Returns (k_corr, F_SCALE).
    """
    G = geometry_factor_G(d, h)
    k_geom = shear_rate_factor_k(d, d_c)

    # Raw (unscaled) kinematics for fitting the measured slope
    dfk = to_kinematics(df, r_arm, force_scale=1.0)
    tau_raw = dfk["torque_Nm"].to_numpy() / G
    omega = dfk["omega_rad_s"].to_numpy()

    # Fit slope from raw data
    slope_meas = regression_through_origin(omega, tau_raw)   # [Pa·s]
    k_fit = slope_meas / mu_ref                              # raw-fit k (will be off if force scale is off)

    # Expected slope from reference + geometry
    slope_exp = mu_ref * k_geom                              # [Pa·s]
    F_SCALE = slope_exp / slope_meas                         # multiply forces (hence τ) by this to match expectation
    k_corr = k_fit * F_SCALE                                 # corrected k (≈ k_geom if ref is right)

    print(f"[CALIBRATION] mu_ref = {mu_ref:.6g} Pa·s")
    print(f"[CALIBRATION] k_geom (from D and D_C) = {k_geom:.6g}")
    print(f"[CALIBRATION] slope_measured τ vs ω = {slope_meas:.6g} Pa·s")
    print(f"[CALIBRATION] slope_expected = {slope_exp:.6g} Pa·s  (= mu_ref * k_geom)")
    print(f"[CALIBRATION] Force-scale F_SCALE = slope_exp/slope_meas = {F_SCALE:.6g}")
    print(f"[CALIBRATION] k_fit (raw) = {k_fit:.6g}")
    print(f"[CALIBRATION] k_corr = k_fit * F_SCALE = {k_corr:.6g}")

    # Save corrected k and the force-scale for later measurement runs
    save_k_path.write_text(f"{k_corr:.8f}")
    save_fscale_path.write_text(f"{F_SCALE:.8f}")
    print(f"[CALIBRATION] Saved k (corrected) to {save_k_path}")
    print(f"[CALIBRATION] Saved F_SCALE to {save_fscale_path}")

    # Plot τ vs ω, with raw fit and "scaled-to-fit" line
    plt.figure(figsize=(6, 4))
    plt.plot(omega, tau_raw, "o", label="data (raw)")
    om_line = np.linspace(max(1e-6, np.nanmin(omega)), np.nanmax(omega), 200)
    plt.plot(om_line, slope_meas * om_line, "-", label=f"fit raw, slope={slope_meas:.2f}")
    plt.plot(om_line, slope_exp * om_line, "--", label=f"expected, slope={slope_exp:.2f}")
    plt.plot(om_line, (slope_meas * F_SCALE) * om_line, "-", label=f"fit scaled, slope≈{(slope_meas*F_SCALE):.2f}")
    plt.xlabel("Angular speed ω (rad s⁻¹)")
    plt.ylabel("Shear stress τ (Pa)")
    plt.title("Calibration: τ vs ω (raw vs scaled)")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

    return k_corr, F_SCALE

# ===========================
# ==== MEASUREMENT MODE =====
# ===========================
def run_measurement(df: pd.DataFrame, d: float, h: float, d_c: float, r_arm: float,
                    k: float, force_scale: float, out_dir: Path, annotate: bool = True) -> Path:
    """Process a run using k for γ̇ = k * ω, applying 'force_scale' to correct the load-cell scale."""
    G = geometry_factor_G(d, h)
    dfx = to_kinematics(df, r_arm, force_scale=force_scale)

    time_s = dfx["time_s"].to_numpy()
    omega = dfx["omega_rad_s"].to_numpy()
    T = dfx["torque_Nm"].to_numpy()

    tau = T / G
    gamma_dot = k * omega

    # integrate γ̇ to get γ
    if len(time_s) >= 2:
        dt = np.diff(time_s)
        area = 0.5 * (gamma_dot[:-1] + gamma_dot[1:]) * dt
        gamma = np.concatenate(([0.0], np.cumsum(area)))
    else:
        gamma = gamma_dot * time_s  # fallback if only one sample

    mu_app = np.full_like(tau, np.nan, dtype=float)
    nz = gamma_dot != 0.0
    mu_app[nz] = tau[nz] / gamma_dot[nz]

    # Yield strength from highest recorded torque
    T_max = float(np.nanmax(T)) if len(T) else float("nan")
    tau_yield = T_max / G if np.isfinite(T_max) else float("nan")

    result = dfx.copy()
    result["tau_Pa"] = tau
    result["gamma_dot_1_per_s"] = gamma_dot
    result["strain_gamma"] = gamma
    result["mu_app_Pa_s"] = mu_app
    result["tau_yield_Pa"] = tau_yield  # same value on each row for convenience

    out_path = out_dir / f"processed_{Path(INPUT_CSV).stem}.csv"
    result.to_csv(out_path, index=False)

    print(f"[MEASUREMENT] Results saved to {out_path}")
    print(f"[MEASUREMENT] Using k = {k:.6g}")
    print(f"[MEASUREMENT] Using F_SCALE = {force_scale:.6g} (applied to force)")
    print(f"[MEASUREMENT] Max torque T_max = {T_max:.6g} N·m")
    print(f"[MEASUREMENT] Yield strength τ_yield = {tau_yield:.6g} Pa")

    # ---- PLOTS ----
    # 1) Shear stress vs strain
    plt.figure(figsize=(6, 4))
    plt.plot(result["strain_gamma"], result["tau_Pa"], "o-", label="τ(γ)")
    if annotate and np.isfinite(tau_yield):
        plt.axhline(tau_yield, linestyle="--", label=f"τ_yield = {tau_yield:.3g} Pa")
    plt.xlabel("Shear strain γ")
    plt.ylabel("Shear stress τ (Pa)")
    plt.title("Shear Stress vs Strain")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

    # 2) Apparent viscosity vs shear rate
    plt.figure(figsize=(6, 4))
    if np.any(nz):
        plt.loglog(result["gamma_dot_1_per_s"][nz], result["mu_app_Pa_s"][nz], "o-")
    plt.xlabel("Shear rate γ̇ (s⁻¹)")
    plt.ylabel("Apparent viscosity μ_app (Pa·s)")
    plt.title("Apparent Viscosity vs Shear Rate")
    plt.grid(True, which="both", ls=":")
    plt.tight_layout()
    plt.show()

    # 3) Shear stress vs shear rate
    plt.figure(figsize=(6, 4))
    plt.plot(result["gamma_dot_1_per_s"], result["tau_Pa"], "o-")
    if annotate and np.isfinite(tau_yield):
        plt.axhline(tau_yield, linestyle="--", label=f"τ_yield = {tau_yield:.3g} Pa")
        plt.legend()
    plt.xlabel("Shear rate γ̇ (s⁻¹)")
    plt.ylabel("Shear stress τ (Pa)")
    plt.title("Shear Stress vs Shear Rate")
    plt.grid(True)
    plt.tight_layout()
    plt.show()

    return out_path

# ===========================
# ========= RUNNER ==========
# ===========================
if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = load_csv(INPUT_CSV)

    # Geometry-based factors
    k_geom = shear_rate_factor_k(D, D_C)
    print(f"[INFO] k_geom from geometry (D={D} m, D_C={D_C} m) = {k_geom:.6g}")

    if MODE.upper() == "CALIBRATION":
        mu_ref = NU_REF * RHO_REF  # Pa·s
        k_corr, F_SCALE = run_calibration(
            df=df,
            d=D,
            h=H,
            d_c=D_C,
            r_arm=R_ARM,
            mu_ref=mu_ref,
            save_k_path=K_FILE,
            save_fscale_path=F_SCALE_FILE,
        )

    elif MODE.upper() == "MEASUREMENT":
        # Priority: OVERRIDE_K > file > k_geom
        if OVERRIDE_K is not None:
            k_val = float(OVERRIDE_K)
            print(f"[MEASUREMENT] Using k from OVERRIDE_K = {k_val:.6g}")
        elif K_FILE.exists():
            try:
                k_val = float(K_FILE.read_text().strip())
                print(f"[MEASUREMENT] Using k from {K_FILE}: {k_val:.6g}")
            except Exception:
                print(f"[WARNING] Could not parse {K_FILE}, falling back to k_geom.")
                k_val = k_geom
        else:
            print("[MEASUREMENT] No k file found, using k_geom from D and D_C.")
            k_val = k_geom

        # Load force-scale; default to 1.0 if not present
        if F_SCALE_FILE.exists():
            try:
                fscale = float(F_SCALE_FILE.read_text().strip())
            except Exception:
                print("[WARNING] Could not parse force_scale.txt; using 1.0")
                fscale = 1.0
        else:
            print("[MEASUREMENT] No force_scale.txt found; using 1.0")
            fscale = 1.0

        # Guard: warn if k is far from geom
        if abs((k_val - k_geom)/k_geom) > 0.5:
            print(f"[WARNING] k ({k_val:.3f}) deviates >50% from geometry ({k_geom:.3f}). "
                  f"Consider re-calibrating. Proceeding with k={k_val:.3f}.")

        run_measurement(
            df=df,
            d=D,
            h=H,
            d_c=D_C,
            r_arm=R_ARM,
            k=k_val,
            force_scale=fscale,
            out_dir=OUTPUT_DIR,
            annotate=ANNOTATE_YIELD,
        )
    else:
        raise ValueError("Invalid MODE. Use 'CALIBRATION' or 'MEASUREMENT'.")
