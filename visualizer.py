import matplotlib.pyplot as plt
import numpy as np

from solar_physics import solar_position


def plot_results(location: dict, results: dict, year: int):
    """Renders a Polar Sun-Path Diagram and the Tilt Optimization Yield Curve."""
    lat = location["lat"]
    lon = location["lon"]

    fig = plt.figure(figsize=(13, 5.5))

    # Subplot 1: Stereographic Polar Sun-Path Diagram
    ax1 = fig.add_subplot(121, projection="polar")
    ax1.set_theta_zero_location("N")
    ax1.set_theta_direction(-1)
    ax1.set_ylim(0, 90)
    ax1.set_yticks([0, 30, 60, 90])
    ax1.set_yticklabels(["90° (Zenith)", "60°", "30°", "0° (Horizon)"], fontsize=8)

    key_days = [
        (172, "Jun 21 (Solstice)", "#dc2626"),
        (80, "Mar 21 (Equinox)", "#059669"),
        (355, "Dec 21 (Solstice)", "#2563eb"),
    ]
    hours = np.linspace(4.0, 20.0, 161)

    for doy, label, color in key_days:
        thetas, radii = [], []
        for h in hours:
            alpha, sun_az = solar_position(doy, h, lat, lon, lon / 15.0)
            if alpha > 0:
                # Convert South-referenced azimuth to North-referenced compass bearing
                thetas.append(np.pi + sun_az)
                radii.append(90.0 - np.degrees(alpha))
        ax1.plot(thetas, radii, label=label, color=color, linewidth=2)

    ax1.set_title(f"Sun-Path Diagram: {location['label']}\n({lat:.2f}°, {lon:.2f}°)", pad=15)
    ax1.legend(loc="lower left", bbox_to_anchor=(-0.15, -0.15), fontsize=8)

    # Subplot 2: Annual Energy Yield vs. Panel Tilt
    ax2 = fig.add_subplot(122)
    tilts = results["tilts"]
    curve = results["annual_yield_curve"]
    best_tilt = results["fixed_tilt"]

    ax2.plot(tilts, curve, color="#d97706", linewidth=2.5, label="Anisotropic POA Yield")
    ax2.axvline(best_tilt, color="#1d4ed8", linestyle="--", label=f"Optimal Fixed: {best_tilt}°")
    ax2.axvline(results["apr_sep_tilt"], color="#059669", linestyle=":", label=f"Apr–Sep Setpoint: {results['apr_sep_tilt']}°")
    ax2.axvline(results["oct_mar_tilt"], color="#7c3aed", linestyle=":", label=f"Oct–Mar Setpoint: {results['oct_mar_tilt']}°")

    ax2.set_title(f"Tilt Angle Optimization ({year} Real Weather)")
    ax2.set_xlabel("Panel Tilt Angle (Degrees from Horizontal)")
    ax2.set_ylabel("Annual Incident Energy (kWh/m²)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=8.5)

    plt.tight_layout()
    plt.show()