import os

SOLAR_CONSTANT = 1367.0     # W/m^2
DEFAULT_ALBEDO = 0.20       # Ground reflectance (0.20 = concrete/soil)
DEFAULT_YEAR = 2025         # Completed historical reference year
CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache")