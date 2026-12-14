from config import DEFAULT_GCR, DEFAULT_YEAR
from optimizer import run_optimization
from visualizer import plot_results
from weather_client import fetch_irradiance_and_weather, geocode_location


def main():
    print("Photovoltaic Tilt, Thermal & Sun-Path Optimizer")
    print("Enter any city or location (or 'q' to quit).\n")

    while True:
        query = input("Location > ").strip()
        if query.lower() in {"q", "quit", "exit"}:
            break
        if not query:
            continue

        gcr_raw = input("Ground Coverage Ratio [0.10-0.95] > ").strip()
        try:
            gcr = float(gcr_raw) if gcr_raw else DEFAULT_GCR
            gcr = min(max(gcr, 0.10), 0.95)
        except ValueError:
            gcr = DEFAULT_GCR

        try:
            loc = geocode_location(query)
            print(f"\nResolved: {loc['label']} | Lat: {loc['lat']:.4f}°, Lon: {loc['lon']:.4f}°")

            weather = fetch_irradiance_and_weather(loc["lat"], loc["lon"], DEFAULT_YEAR, loc["timezone"])
            res = run_optimization(loc, weather, gcr=gcr)

            print("-" * 62)
            print(f"Array Orientation          : {res['panel_direction']}")
            print(f"Unconstrained Optimal Tilt : {res['unconstrained_tilt']}°  ({res['unconstrained_yield']:.1f} kWh/m²)")
            print(f"GCR={gcr:.2f} Shaded Opt Tilt   : {res['constrained_tilt']}°  ({res['constrained_yield']:.1f} kWh/m² | +{res['gain_vs_flat_pct']:.1f}% vs flat)")
            print(f"Thermal Derating Loss      : -{res['thermal_loss_pct']:.1f}% (Faiman cell temp loss vs 25°C STC)")
            print(f"2-Season Schedule (Shaded) : Apr–Sep: {res['apr_sep_tilt']}° | Oct–Mar: {res['oct_mar_tilt']}° (+{res['seasonal_gain_pct']:.1f}% vs fixed)")
            print(f"Dual-Axis Tracking Cap     : {res['tracking_yield']:.1f} kWh/m² (+{res['tracking_gain_pct']:.1f}% vs fixed)")
            print("-" * 62 + "\n")

            plot_results(loc, res, DEFAULT_YEAR)

        except Exception as e:  # noqa: BLE001
            print(f"Error: {e}\n")


if __name__ == "__main__":
    main()