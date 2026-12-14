import requests
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# ==========================================
# 1. CONFIGURATION
# ==========================================
LATITUDE = 31.3260          # Degrees North (+ for North, - for South)
LONGITUDE = 75.5762         # Degrees East (+ for East, - for West)
TIMEZONE = "Asia/Kolkata"   # IANA timezone string
YEAR = 2025                 # Full completed historical year
PANEL_AZIMUTH = 0.0         # 0° = True South, -90° = East, +90° = West
ALBEDO = 0.20               # Ground reflectance (0.20 = concrete/grass, 0.70 = snow)

# ==========================================
# 2. FETCH REAL WEATHER DATA (OPEN-METEO)
# ==========================================
def fetch_open_meteo_irradiance(lat, lon, year, tz):
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "hourly": "shortwave_radiation,direct_normal_irradiance,diffuse_radiation",
        "timezone": tz
    }
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

# ==========================================
# 3. SOLAR GEOMETRY & POA TRANSPOSITION
# ==========================================
def solar_position(day_of_year, local_hour, lat_deg, lon_deg, utc_offset_hours):
    lat = np.radians(lat_deg)
    gamma = 2.0 * np.pi * (day_of_year - 1) / 365.0

    # Spencer's Fourier series for solar declination (radians)
    decl = (0.006918
            - 0.399912 * np.cos(gamma) + 0.070257 * np.sin(gamma)
            - 0.006758 * np.cos(2 * gamma) + 0.000907 * np.sin(2 * gamma)
            - 0.002697 * np.cos(3 * gamma) + 0.001480 * np.sin(3 * gamma))

    # Equation of Time (minutes)
    eot = 229.18 * (0.000075
                    + 0.001868 * np.cos(gamma) - 0.032077 * np.sin(gamma)
                    - 0.014615 * np.cos(2 * gamma) - 0.040849 * np.sin(2 * gamma))

    # True solar time from local standard clock time
    lstm = 15.0 * utc_offset_hours
    time_offset_hours = (eot + 4.0 * (lon_deg - lstm)) / 60.0
    true_solar_hour = local_hour + time_offset_hours

    omega = np.radians(15.0 * (true_solar_hour - 12.0))
    sin_alpha = np.clip(
        np.sin(lat) * np.sin(decl) + np.cos(lat) * np.cos(decl) * np.cos(omega),
        -1.0, 1.0
    )
    alpha = np.arcsin(sin_alpha)

    cos_az = np.clip(
        (np.sin(alpha) * np.sin(lat) - np.sin(decl)) / (np.cos(alpha) * np.cos(lat) + 1e-10),
        -1.0, 1.0
    )
    azimuth = np.arccos(cos_az)
    azimuth = np.abs(azimuth) if true_solar_hour > 12.0 else -np.abs(azimuth)

    return alpha, azimuth

def compute_poa_vectorized(ghi, dni, dhi, alpha, sun_az, tilt_rad_arr, panel_az_rad):
    if alpha <= 0 or ghi <= 0:
        return np.zeros_like(tilt_rad_arr), 0.0

    cos_theta = np.maximum(
        0.0,
        np.sin(alpha) * np.cos(tilt_rad_arr)
        + np.cos(alpha) * np.sin(tilt_rad_arr) * np.cos(sun_az - panel_az_rad)
    )

    i_beam = dni * cos_theta
    i_diffuse = dhi * (1.0 + np.cos(tilt_rad_arr)) / 2.0
    i_reflected = ghi * ALBEDO * (1.0 - np.cos(tilt_rad_arr)) / 2.0

    poa_arr = i_beam + i_diffuse + i_reflected
    tracking_poa = (
        dni
        + dhi * (1.0 + np.sin(alpha)) / 2.0
        + ghi * ALBEDO * (1.0 - np.sin(alpha)) / 2.0
    )
    return poa_arr, tracking_poa

# ==========================================
# 4. RUN OPTIMIZATION ON REAL WEATHER DATA
# ==========================================
print(f"Fetching {YEAR} hourly irradiance data from Open-Meteo...")
data = fetch_open_meteo_irradiance(LATITUDE, LONGITUDE, YEAR, TIMEZONE)
utc_offset_hours = data.get("utc_offset_seconds", 0) / 3600.0
hourly = data["hourly"]

times = hourly["time"]
ghi_arr = np.nan_to_num(np.array(hourly["shortwave_radiation"], dtype=float))
dni_arr = np.nan_to_num(np.array(hourly["direct_normal_irradiance"], dtype=float))
dhi_arr = np.nan_to_num(np.array(hourly["diffuse_radiation"], dtype=float))

tilts = np.arange(0, 91, 1)
tilt_rad_arr = np.radians(tilts)
panel_az_rad = np.radians(PANEL_AZIMUTH)

monthly_energy = np.zeros((12, len(tilts)))
tracking_total_kwh = 0.0

for idx, ts in enumerate(times):
    ghi, dni, dhi = ghi_arr[idx], dni_arr[idx], dhi_arr[idx]
    if ghi <= 0:
        continue

    dt = datetime.fromisoformat(ts)
    doy = dt.timetuple().tm_yday
    month_idx = dt.month - 1

    # Evaluate solar geometry at midpoint of preceding hour
    midpoint_hour = dt.hour - 0.5
    alpha, sun_az = solar_position(doy, midpoint_hour, LATITUDE, LONGITUDE, utc_offset_hours)

    poa_arr, trk_poa = compute_poa_vectorized(
        ghi, dni, dhi, alpha, sun_az, tilt_rad_arr, panel_az_rad
    )
    monthly_energy[month_idx] += poa_arr / 1000.0
    tracking_total_kwh += trk_poa / 1000.0

# ==========================================
# 5. AGGREGATE RESULTS & VISUALIZE
# ==========================================
annual_yield_by_tilt = np.sum(monthly_energy, axis=0)
best_fixed_tilt = tilts[np.argmax(annual_yield_by_tilt)]
max_fixed_yield = np.max(annual_yield_by_tilt)
flat_yield = annual_yield_by_tilt[0]

monthly_opt_tilts = [tilts[np.argmax(monthly_energy[m])] for m in range(12)]
monthly_opt_yields = [np.max(monthly_energy[m]) for m in range(12)]

month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
print(f"\n--- REAL-WEATHER SOLAR REPORT ({YEAR} | {LATITUDE}°N, {LONGITUDE}°E) ---")
print(f"Optimal Fixed Annual Tilt : {best_fixed_tilt}°")
print(f"Real-Weather Fixed Yield  : {max_fixed_yield:.1f} kWh/m² (+{((max_fixed_yield/flat_yield)-1)*100:.1f}% vs flat)")
print(f"Monthly Adjusted Yield    : {sum(monthly_opt_yields):.1f} kWh/m² (+{((sum(monthly_opt_yields)/max_fixed_yield)-1)*100:.1f}% vs fixed)")
print(f"Dual-Axis Tracking Yield  : {tracking_total_kwh:.1f} kWh/m² (+{((tracking_total_kwh/max_fixed_yield)-1)*100:.1f}% vs fixed)")
print("\nMonthly Optimal Tilt Schedule:")
for name, t, y in zip(month_names, monthly_opt_tilts, monthly_opt_yields):
    print(f"  {name}: {t:2d}°  ({y:.1f} kWh/m²)")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

ax1.plot(tilts, annual_yield_by_tilt, color='#d97706', linewidth=2.5)
ax1.axvline(best_fixed_tilt, color='#1d4ed8', linestyle='--', label=f'Optimal Fixed Tilt: {best_fixed_tilt}°')
ax1.set_title(f'Real-Weather Annual Yield vs. Tilt ({YEAR})')
ax1.set_xlabel('Panel Tilt Angle (Degrees)')
ax1.set_ylabel('Annual Energy Yield (kWh/m²)')
ax1.grid(True, alpha=0.3)
ax1.legend()

bars = ax2.bar(month_names, monthly_opt_tilts, color='#059669', alpha=0.85)
ax2.axhline(best_fixed_tilt, color='#1d4ed8', linestyle='--', label=f'Fixed Annual ({best_fixed_tilt}°)')
ax2.set_title('Optimal Tilt Angle by Month (Weather-Adjusted)')
ax2.set_ylabel('Optimal Tilt Angle (Degrees)')
ax2.set_ylim(0, 75)
ax2.grid(True, axis='y', alpha=0.3)
ax2.legend()

for bar in bars:
    yval = bar.get_height()
    ax2.text(bar.get_x() + bar.get_width() / 2.0, yval + 1.2, f'{int(yval)}°', ha='center', fontsize=9)

plt.tight_layout()
plt.show()