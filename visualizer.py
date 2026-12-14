import matplotlib.pyplot as plt
import numpy as np

from solar_physics import solar_position


def plot_results(location: dict, results: dict, year: int):
    """Renders Polar Sun-Path, Multi-Regime Electrical Yield Curves, and Azimuth-Tilt Heatmap."""
    lat = location["lat"]
    lon = location["lon"]

    fig = plt.figure(figsize=(16, 5.2))

    # 1. Stereographic Polar Sun-Path Diagram
    ax1 = fig.add_subplot(131, projection="polar")
    ax1.set_theta_zero_location("N")
    ax1.set_theta_direction(-1)
    ax1.set_ylim(0, 90)
    ax1.set_yticks([0, 30, 60, 90])
    ax1.set_yticklabels(["90°", "60°", "30°", "0°"], fontsize=8)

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
                thetas.append(np.pi + sun_az)
                radii.append(90.0 - np.degrees(alpha))
        ax1.plot(thetas, radii, label=label, color=color, linewidth=2)

    ax1.set_title(f"Sun-Path: {location['label']}\n({lat:.2f}°, {lon:.2f}°)", fontsize=10, pad=14)
    ax1.legend(loc="lower left", bbox_to_anchor=(-0.18, -0.18), fontsize=7.5)

    # 2. Electrical Yield vs. Tilt (Thermal + Inter-Row Shading Breakdown)
    ax2 = fig.add_subplot(132)
    tilts = results["tilts"]
    ax2.plot(tilts, results["ideal_stc_curve"], color="#9ca3af", linestyle="--", linewidth=1.5, label="Ideal 25°C STC (No Losses)")
    ax2.plot(tilts, results["unconstrained_elec_curve"], color="#d97706", linewidth=2, label=f"Thermal-Derated (Opt: {results['unconstrained_tilt']}°)")
    ax2.plot(tilts, results["shaded_elec_curve"], color="#1d4ed8", linewidth=2.5, label=f"Thermal + GCR {results['gcr']:.2f} (Opt: {results['constrained_tilt']}°)")
    ax2.axvline(results["constrained_tilt"], color="#1d4ed8", linestyle=":", alpha=0.8)

    ax2.set_title(f"Electrical Output vs. Tilt ({year})", fontsize=10)
    ax2.set_xlabel("Panel Tilt Angle (Degrees)")
    ax2.set_ylabel("Annual Electrical Yield (kWh/m²)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(fontsize=7.5)

    # 3. 2D Roof Azimuth vs. Tilt Sensitivity Heatmap
    ax3 = fig.add_subplot(133)
    az_offsets = results["az_offsets"]
    sweep_tilts = results["sweep_tilts"]
    grid = results["sensitivity_grid_kwh"]

    im = ax3.contourf(az_offsets, sweep_tilts, grid.T, levels=18, cmap="YlOrRd")
    cbar = fig.colorbar(im, ax=ax3, pad=0.02)
    cbar.set_label("Electrical Yield (kWh/m²)", fontsize=8)

    # Overlay 97% of maximum yield contour
    max_grid_yield = np.max(grid)
    cs = ax3.contour(az_offsets, sweep_tilts, grid.T, levels=[0.97 * max_grid_yield], colors="black", linestyles="--", linewidths=1.2)
    ax3.clabel(cs, fmt="97%% Peak", fontsize=7.5)

    ax3.set_title("Roof Azimuth vs. Tilt Sensitivity", fontsize=10)
    ax3.set_xlabel("Azimuth Offset from Equator (0° = Optimal)")
    ax3.set_ylabel("Panel Tilt Angle (Degrees)")

    plt.tight_layout()
    plt.show()