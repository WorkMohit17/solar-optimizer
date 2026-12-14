import numpy as np

from config import (
    DEFAULT_ALBEDO,
    FAIMAN_U0,
    FAIMAN_U1,
    SOLAR_CONSTANT,
    STC_EFFICIENCY,
    TEMP_COEFF_GAMMA,
)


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


def compute_array_yield(
    day_of_year: int,
    ghi: float,
    dni: float,
    dhi: float,
    temp_amb: float,
    wind_ms: float,
    alpha: float,
    sun_az: float,
    tilt_rad,
    panel_az_rad,
    gcr: float | None = None,
):
    """
    Computes vectorized optical POA (W/m^2) and thermal-derated electrical power (W/m^2).
    Supports broadcasting between tilt_rad and panel_az_rad arrays.
    If gcr is provided, applies inter-row self-shading across 3 bypass-diode substrings.
    """
    sin_alpha = np.sin(alpha)
    cos_alpha = np.cos(alpha)
    cos_az_diff = np.cos(sun_az - panel_az_rad)

    cos_theta = np.maximum(
        0.0,
        sin_alpha * np.cos(tilt_rad) + cos_alpha * np.sin(tilt_rad) * cos_az_diff,
    )

    # Hay-Davies Anisotropy Index
    i_ext = SOLAR_CONSTANT * (1.0 + 0.033 * np.cos(2.0 * np.pi * day_of_year / 365.0))
    ai = np.clip(dni / i_ext, 0.0, 1.0)
    rb = cos_theta / sin_alpha if alpha > np.radians(5.0) else 0.0

    i_beam = dni * cos_theta

    # Inter-row self-shading penalty when Ground Coverage Ratio (GCR) is active
    if gcr is not None and gcr > 0.0:
        tan_alpha = max(np.tan(alpha), 1e-4)
        row_pitch = 1.0 / gcr
        x_tip = np.cos(tilt_rad) + (np.sin(tilt_rad) * np.maximum(0.0, cos_az_diff)) / tan_alpha
        f_shade = np.clip(1.0 - (row_pitch / np.maximum(x_tip, 1e-6)), 0.0, 1.0)
        # 3 landscape bypass-diode substrings: shadow on bottom third drops 1/3 beam output
        diode_loss = np.ceil(f_shade * 3.0) / 3.0
        i_beam = i_beam * (1.0 - diode_loss)

    i_diffuse = dhi * (ai * rb + (1.0 - ai) * (1.0 + np.cos(tilt_rad)) / 2.0)
    i_reflected = ghi * DEFAULT_ALBEDO * (1.0 - np.cos(tilt_rad)) / 2.0

    poa_w = i_beam + i_diffuse + i_reflected

    # Faiman cell temperature model & thermal derating
    u_loss = FAIMAN_U0 + FAIMAN_U1 * max(0.0, wind_ms)
    t_cell = temp_amb + (poa_w / u_loss)
    eta_thermal = np.clip(1.0 + TEMP_COEFF_GAMMA * (t_cell - 25.0), 0.50, 1.15)
    elec_w = poa_w * STC_EFFICIENCY * eta_thermal

    return poa_w, elec_w


def compute_tracking_yield(day_of_year: int, ghi: float, dni: float, dhi: float, temp_amb: float, wind_ms: float, alpha: float):
    """Computes theoretical dual-axis sun-tracking electrical power (W/m^2)."""
    sin_alpha = np.sin(alpha)
    i_ext = SOLAR_CONSTANT * (1.0 + 0.033 * np.cos(2.0 * np.pi * day_of_year / 365.0))
    ai = np.clip(dni / i_ext, 0.0, 1.0)

    poa_w = (
        dni
        + dhi * (ai + (1.0 - ai) * (1.0 + sin_alpha) / 2.0)
        + ghi * DEFAULT_ALBEDO * (1.0 - sin_alpha) / 2.0
    )
    u_loss = FAIMAN_U0 + FAIMAN_U1 * max(0.0, wind_ms)
    t_cell = temp_amb + (poa_w / u_loss)
    eta_thermal = np.clip(1.0 + TEMP_COEFF_GAMMA * (t_cell - 25.0), 0.50, 1.15)
    return poa_w * STC_EFFICIENCY * eta_thermal