import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")
EXPORT_DIR = os.path.join(BASE_DIR, "export")

SOLAR_CONSTANT = 1367.0       # W/m^2
DEFAULT_ALBEDO = 0.20         # Ground reflectance (concrete/soil)
DEFAULT_YEAR = 2025           # Completed historical reference year
DEFAULT_GCR = 0.50            # Default Ground Coverage Ratio (row pitch = 2x panel length)

# Photovoltaic Module Electrical & Thermal Parameters (Monocrystalline Silicon)
STC_EFFICIENCY = 0.20         # 20.0% efficiency at 25°C STC
TEMP_COEFF_GAMMA = -0.004     # -0.40% / °C power temperature coefficient
FAIMAN_U0 = 25.0              # W/(m^2*K) constant heat loss component
FAIMAN_U1 = 6.84              # W/(m^3*s*K) wind-driven convective cooling component