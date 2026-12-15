# Photovoltaic Tilt Angle, Thermal & Sun-Path Optimizer

An interactive photovoltaic engineering simulation tool that resolves any global location, fetches a full year (8,760 hours) of historical weather and solar irradiance data, and computes optimal panel tilt angles under real-world thermal and self-shading constraints.

## What We Are Building

Standard solar calculators rely on static "latitude ± 15°" rules and assume clear skies with zero losses. This project models real photovoltaic system physics across four layers:

1. **Geocoding & Historical Weather Pipeline (`weather_client.py`):** Resolves any city name to exact coordinates and timezone via the Open-Meteo Geocoding API, downloads hourly Global Horizontal Irradiance (GHI), Direct Normal Irradiance (DNI), Diffuse Horizontal Irradiance (DHI), ambient temperature, and wind speed from the Open-Meteo Archive API, and caches responses locally in JSON format.
2. **Astronomical & Photovoltaic Physics Engine (`solar_physics.py`):** Computes true solar position using Spencer's Fourier series and the Equation of Time, transposes irradiance onto tilted surfaces via the Hay-Davies anisotropic sky model, applies inter-row self-shading penalties across 3 bypass-diode substrings, and computes silicon cell temperature derating via the Faiman thermal model.
3. **Multi-Regime Optimization Engine (`optimizer.py`):** Evaluates tilt angles from 0° to 90° across all 8,760 hours to find:
   - Unconstrained Optimal Fixed Tilt
   - GCR-Constrained (Shaded) Optimal Fixed Tilt
   - 2-Season Manual Adjustment Setpoints (Apr–Sep and Oct–Mar)
   - Dual-Axis Sun-Tracking Theoretical Ceiling
   - 2D Roof Azimuth (-90° to +90°) vs. Tilt (0° to 60°) Yield Sensitivity Matrix
4. **Visualization & Embedded Firmware Export (`visualizer.py`, `exporter.py`):** Renders a three-panel engineering dashboard (Stereographic Polar Sun-Path Diagram, Electrical Yield vs. Tilt Curve, and Azimuth-Tilt Sensitivity Heatmap) and exports an open-loop C++ solar tracker lookup header (`sun_schedule_<city>.h`) for ESP32/Arduino microcontrollers.

---

## Project Structure

```text
solar-optimizer/
├── config.py           # Physical constants, module specs, and directory paths
├── weather_client.py   # Geocoding API + cached Open-Meteo weather fetcher
├── solar_physics.py    # Solar geometry, Hay-Davies POA, Faiman thermal, and GCR shading
├── optimizer.py        # 1D tilt solver, 2-season optimizer, and 2D sensitivity sweep
├── visualizer.py       # Polar sun-path, yield breakdown curves, and sensitivity heatmap
├── exporter.py         # C++ header generator for ESP32/Arduino dual-axis trackers
├── main.py             # Interactive CLI entry point
├── cache/              # Auto-generated local JSON weather cache
└── export/             # Auto-generated C++ microcontroller lookup headers
```

---

## 5. How to Setup & Run (Python 3.11)

### Step 1: Open Terminal in Project Folder
Navigate to your project directory (`solar-optimizer`) in Command Prompt, PowerShell, or VS Code Terminal.

### Step 2: Create a Virtual Environment using Python 3.11
```bash
py -3.11 -m venv .venv
```
*(On Linux/macOS, use `python3.11 -m venv .venv`)*

### Step 3: Activate the Virtual Environment
* **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
* **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
* **Linux / macOS:**
  ```bash
  source .venv/bin/activate
  ```

### Step 4: Install Required Libraries
```bash
pip install matplotlib numpy requests
```

### Step 5: Run the Application
```bash
python main.py
```

### Step 6: Interactive Usage
1. Type any city or location name at the prompt (e.g., `Kota`, `Jalandhar`, `Leh`, `Munich`, `Sydney`) and press **Enter**.
2. View the calculated optimal fixed tilt, thermal derating loss, 2-season schedule, dual-axis tracking gain, and exported C++ file path in the terminal.
3. Inspect the 3-panel visualization window (Polar Sun-Path, Electrical Output vs. Tilt, and Roof Azimuth vs. Tilt Heatmap). Close the plot window to query another location, or enter `q` to exit.

