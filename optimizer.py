from datetime import datetime

import numpy as np

from config import STC_EFFICIENCY
from solar_physics import compute_array_yield, compute_tracking_yield, solar_position


def run_optimization(location: dict, weather_data: dict, gcr: float) -> dict:
    """
    Solves:
    1. Unconstrained optical vs. thermal-derated electrical tilt curves (0°-90°)
    2. GCR-constrained (self-shading) optimal tilt and 2-season schedule
    3. 2D Roof Azimuth (-90°..+90°) vs. Tilt (0°..60°) sensitivity matrix
    """
    lat = location["lat"]
    lon = location["lon"]
    base_panel_az_deg = 0.0 if lat >= 0 else 180.0
    base_panel_az_rad = np.radians(base_panel_az_deg)

    utc_offset_hours = weather_data.get("utc_offset_seconds", 0) / 3600.0
    hourly = weather_data["hourly"]

    times = hourly["time"]
    ghi_arr = np.nan_to_num(np.array(hourly["shortwave_radiation"], dtype=float))
    dni_arr = np.nan_to_num(np.array(hourly["direct_normal_irradiance"], dtype=float))
    dhi_arr = np.nan_to_num(np.array(hourly["diffuse_radiation"], dtype=float))
    temp_arr = np.nan_to_num(np.array(hourly["temperature_2m"], dtype=float), nan=25.0)
    wind_arr = np.nan_to_num(np.array(hourly["wind_speed_10m"], dtype=float), nan=2.0)

    # 1D sweep grids (0° to 90°)
    tilts = np.arange(0, 91, 1)
    tilt_rad = np.radians(tilts)

    optical_monthly = np.zeros((12, len(tilts)))
    elec_unconstrained_monthly = np.zeros((12, len(tilts)))
    elec_shaded_monthly = np.zeros((12, len(tilts)))
    tracking_elec_kwh = 0.0

    # 2D sensitivity grid: Azimuth offsets (-90° to +90°, step 5°) x Tilts (0° to 60°, step 2°)
    az_offsets = np.arange(-90, 95, 5)
    sweep_tilts = np.arange(0, 62, 2)
    az_grid_rad = np.radians(base_panel_az_deg + az_offsets)[:, None]
    tilt_grid_rad = np.radians(sweep_tilts)[None, :]
    sensitivity_grid_kwh = np.zeros((len(az_offsets), len(sweep_tilts)))

    for idx, ts in enumerate(times):
        ghi = ghi_arr[idx]
        if ghi <= 0:
            continue

        dt = datetime.fromisoformat(ts)
        doy = dt.timetuple().tm_yday
        m_idx = dt.month - 1

        alpha, sun_az = solar_position(doy, dt.hour - 0.5, lat, lon, utc_offset_hours)
        if alpha <= 0:
            continue

        dni, dhi = dni_arr[idx], dhi_arr[idx]
        t_amb, wind = temp_arr[idx], wind_arr[idx]

        # 1. Unconstrained optical & electrical
        opt_w, elec_w = compute_array_yield(
            doy, ghi, dni, dhi, t_amb, wind, alpha, sun_az, tilt_rad, base_panel_az_rad, gcr=None
        )
        optical_monthly[m_idx] += opt_w / 1000.0
        elec_unconstrained_monthly[m_idx] += elec_w / 1000.0

        # 2. GCR-constrained electrical
        _, shaded_elec_w = compute_array_yield(
            doy, ghi, dni, dhi, t_amb, wind, alpha, sun_az, tilt_rad, base_panel_az_rad, gcr=gcr
        )
        elec_shaded_monthly[m_idx] += shaded_elec_w / 1000.0

        # 3. Dual-axis tracking electrical
        tracking_elec_kwh += compute_tracking_yield(doy, ghi, dni, dhi, t_amb, wind, alpha) / 1000.0

        # 4. 2D Azimuth x Tilt sensitivity sweep (with GCR constraint)
        _, grid_elec_w = compute_array_yield(
            doy, ghi, dni, dhi, t_amb, wind, alpha, sun_az, tilt_grid_rad, az_grid_rad, gcr=gcr
        )
        sensitivity_grid_kwh += grid_elec_w / 1000.0

    # Aggregate 1D curves
    ideal_stc_curve = np.sum(optical_monthly, axis=0) * STC_EFFICIENCY
    unconstrained_elec_curve = np.sum(elec_unconstrained_monthly, axis=0)
    shaded_elec_curve = np.sum(elec_shaded_monthly, axis=0)

    unconstrained_tilt = int(tilts[np.argmax(unconstrained_elec_curve)])
    unconstrained_yield = float(np.max(unconstrained_elec_curve))

    constrained_tilt = int(tilts[np.argmax(shaded_elec_curve)])
    constrained_yield = float(np.max(shaded_elec_curve))
    flat_yield = float(shaded_elec_curve[0])

    # Thermal derating loss at optimal constrained tilt
    ideal_at_opt = float(ideal_stc_curve[constrained_tilt])
    thermal_loss_pct = (1.0 - (unconstrained_elec_curve[constrained_tilt] / ideal_at_opt)) * 100.0

    # 2-Season Schedule under GCR constraint
    apr_sep_curve = np.sum(elec_shaded_monthly[3:9], axis=0)
    oct_mar_curve = np.sum(elec_shaded_monthly[[9, 10, 11, 0, 1, 2]], axis=0)

    apr_sep_tilt = int(tilts[np.argmax(apr_sep_curve)])
    oct_mar_tilt = int(tilts[np.argmax(oct_mar_curve)])
    seasonal_yield = float(np.max(apr_sep_curve) + np.max(oct_mar_curve))

    return {
        "gcr": gcr,
        "tilts": tilts,
        "ideal_stc_curve": ideal_stc_curve,
        "unconstrained_elec_curve": unconstrained_elec_curve,
        "shaded_elec_curve": shaded_elec_curve,
        "panel_direction": "True South (180° Compass)" if lat >= 0 else "True North (0° Compass)",
        "unconstrained_tilt": unconstrained_tilt,
        "unconstrained_yield": unconstrained_yield,
        "constrained_tilt": constrained_tilt,
        "constrained_yield": constrained_yield,
        "gain_vs_flat_pct": ((constrained_yield / flat_yield) - 1.0) * 100.0,
        "thermal_loss_pct": thermal_loss_pct,
        "apr_sep_tilt": apr_sep_tilt,
        "oct_mar_tilt": oct_mar_tilt,
        "seasonal_yield": seasonal_yield,
        "seasonal_gain_pct": ((seasonal_yield / constrained_yield) - 1.0) * 100.0,
        "tracking_yield": float(tracking_elec_kwh),
        "tracking_gain_pct": ((tracking_elec_kwh / constrained_yield) - 1.0) * 100.0,
        "az_offsets": az_offsets,
        "sweep_tilts": sweep_tilts,
        "sensitivity_grid_kwh": sensitivity_grid_kwh,
    }