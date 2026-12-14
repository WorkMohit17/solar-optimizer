from datetime import datetime

import numpy as np

from solar_physics import hay_davies_poa, solar_position


def run_optimization(location: dict, weather_data: dict) -> dict:
    """Evaluates tilt angles 0°-90° across 8,760 hours and computes optimal setpoints."""
    lat = location["lat"]
    lon = location["lon"]
    # Northern Hemisphere -> True South (0°); Southern Hemisphere -> True North (180°)
    panel_az_deg = 0.0 if lat >= 0 else 180.0
    panel_az_rad = np.radians(panel_az_deg)

    utc_offset_hours = weather_data.get("utc_offset_seconds", 0) / 3600.0
    hourly = weather_data["hourly"]

    times = hourly["time"]
    ghi_arr = np.nan_to_num(np.array(hourly["shortwave_radiation"], dtype=float))
    dni_arr = np.nan_to_num(np.array(hourly["direct_normal_irradiance"], dtype=float))
    dhi_arr = np.nan_to_num(np.array(hourly["diffuse_radiation"], dtype=float))

    tilts = np.arange(0, 91, 1)
    tilt_rad_arr = np.radians(tilts)
    monthly_energy = np.zeros((12, len(tilts)))
    tracking_kwh = 0.0

    for idx, ts in enumerate(times):
        ghi, dni, dhi = ghi_arr[idx], dni_arr[idx], dhi_arr[idx]
        if ghi <= 0:
            continue

        dt = datetime.fromisoformat(ts)
        doy = dt.timetuple().tm_yday
        month_idx = dt.month - 1

        alpha, sun_az = solar_position(doy, dt.hour - 0.5, lat, lon, utc_offset_hours)
        poa_arr, trk_poa = hay_davies_poa(
            doy, ghi, dni, dhi, alpha, sun_az, tilt_rad_arr, panel_az_rad
        )
        monthly_energy[month_idx] += poa_arr / 1000.0
        tracking_kwh += trk_poa / 1000.0

    annual_yield_curve = np.sum(monthly_energy, axis=0)
    fixed_tilt = int(tilts[np.argmax(annual_yield_curve)])
    fixed_yield = float(np.max(annual_yield_curve))
    flat_yield = float(annual_yield_curve[0])

    # 2-Season Optimization: Apr-Sep (indices 3..8) vs Oct-Mar (indices 9..11, 0..2)
    apr_sep_curve = np.sum(monthly_energy[3:9], axis=0)
    oct_mar_curve = np.sum(monthly_energy[[9, 10, 11, 0, 1, 2]], axis=0)

    apr_sep_tilt = int(tilts[np.argmax(apr_sep_curve)])
    oct_mar_tilt = int(tilts[np.argmax(oct_mar_curve)])
    seasonal_yield = float(np.max(apr_sep_curve) + np.max(oct_mar_curve))

    return {
        "tilts": tilts,
        "annual_yield_curve": annual_yield_curve,
        "panel_direction": "True South (180° Compass)" if lat >= 0 else "True North (0° Compass)",
        "fixed_tilt": fixed_tilt,
        "fixed_yield": fixed_yield,
        "gain_vs_flat_pct": ((fixed_yield / flat_yield) - 1.0) * 100.0,
        "apr_sep_tilt": apr_sep_tilt,
        "oct_mar_tilt": oct_mar_tilt,
        "seasonal_yield": seasonal_yield,
        "seasonal_gain_pct": ((seasonal_yield / fixed_yield) - 1.0) * 100.0,
        "tracking_yield": float(tracking_kwh),
        "tracking_gain_pct": ((tracking_kwh / fixed_yield) - 1.0) * 100.0,
    }