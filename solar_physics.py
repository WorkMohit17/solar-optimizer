import numpy as np

from config import DEFAULT_ALBEDO, SOLAR_CONSTANT


def solar_position(day_of_year: int, local_hour: float, lat_deg: float, lon_deg: float, utc_offset_hours: float):
    """Computes solar elevation and azimuth (0° = South, - = East, + = West)."""
    lat = np.radians(lat_deg)
    gamma = 2.0 * np.pi * (day_of_year - 1) / 365.0

    # Spencer's Fourier series for solar declination
    decl = (
        0.006918
        - 0.399912 * np.cos(gamma) + 0.070257 * np.sin(gamma)
        - 0.006758 * np.cos(2 * gamma) + 0.000907 * np.sin(2 * gamma)
        - 0.002697 * np.cos(3 * gamma) + 0.001480 * np.sin(3 * gamma)
    )

    # Equation of Time (minutes)
    eot = 229.18 * (
        0.000075
        + 0.001868 * np.cos(gamma) - 0.032077 * np.sin(gamma)
        - 0.014615 * np.cos(2 * gamma) - 0.040849 * np.sin(2 * gamma)
    )

    lstm = 15.0 * utc_offset_hours
    true_solar_hour = local_hour + (eot + 4.0 * (lon_deg - lstm)) / 60.0

    omega = np.radians(15.0 * (true_solar_hour - 12.0))
    sin_alpha = np.clip(
        np.sin(lat) * np.sin(decl) + np.cos(lat) * np.cos(decl) * np.cos(omega),
        -1.0,
        1.0,
    )
    alpha = np.arcsin(sin_alpha)

    cos_az = np.clip(
        (np.sin(alpha) * np.sin(lat) - np.sin(decl)) / (np.cos(alpha) * np.cos(lat) + 1e-10),
        -1.0,
        1.0,
    )
    azimuth = np.arccos(cos_az)
    azimuth = np.abs(azimuth) if true_solar_hour > 12.0 else -np.abs(azimuth)

    return alpha, azimuth


def hay_davies_poa(day_of_year: int, ghi: float, dni: float, dhi: float, alpha: float, sun_az: float, tilt_rad_arr: np.ndarray, panel_az_rad: float):
    """Hay-Davies anisotropic sky transposition model for Plane-of-Array irradiance."""
    if alpha <= 0 or ghi <= 0:
        return np.zeros_like(tilt_rad_arr), 0.0

    sin_alpha = np.sin(alpha)
    cos_theta = np.maximum(
        0.0,
        sin_alpha * np.cos(tilt_rad_arr)
        + np.cos(alpha) * np.sin(tilt_rad_arr) * np.cos(sun_az - panel_az_rad),
    )

    # Extraterrestrial irradiance & Anisotropy Index (Ai)
    i_ext = SOLAR_CONSTANT * (1.0 + 0.033 * np.cos(2.0 * np.pi * day_of_year / 365.0))
    ai = np.clip(dni / i_ext, 0.0, 1.0)

    # Beam transposition factor (clamped near horizon to prevent division instability)
    rb = cos_theta / sin_alpha if alpha > np.radians(5.0) else 0.0

    i_beam = dni * cos_theta
    i_diffuse = dhi * (ai * rb + (1.0 - ai) * (1.0 + np.cos(tilt_rad_arr)) / 2.0)
    i_reflected = ghi * DEFAULT_ALBEDO * (1.0 - np.cos(tilt_rad_arr)) / 2.0

    poa_arr = i_beam + i_diffuse + i_reflected
    tracking_poa = (
        dni
        + dhi * (ai + (1.0 - ai) * (1.0 + sin_alpha) / 2.0)
        + ghi * DEFAULT_ALBEDO * (1.0 - sin_alpha) / 2.0
    )
    return poa_arr, tracking_poa