import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")
EXPORT_DIR = os.path.join(BASE_DIR, "export")

SOLAR_CONSTANT = 1367.0       
DEFAULT_ALBEDO = 0.20         
DEFAULT_YEAR = 2025           
DEFAULT_GCR = 0.50            

STC_EFFICIENCY = 0.20         
TEMP_COEFF_GAMMA = -0.004     
FAIMAN_U0 = 25.0              
FAIMAN_U1 = 6.84              