from config import DEFAULT_YEAR
from optimizer import run_optimization
from visualizer import plot_results
from weather_client import fetch_irradiance, geocode_location


def main():
    print("=== Interactive Solar Tilt & Sun-Path Optimizer ===")
    print("Enter any city or location (or 'q' to quit).\n")

    while True:
        query = input("Location > ").strip()
        if query.lower() in {"q", "quit", "exit"}:
            break
        if not query:
            continue

        try:
            loc = geocode_location(query)
            print(f"Resolved: {loc['label']} | Lat: {loc['lat']:.4f}°, Lon: {loc['lon']:.4f}°")

            weather = fetch_irradiance(loc["lat"], loc["lon"], DEFAULT_YEAR, loc["timezone"])
            res = run_optimization(loc, weather)

            print("-" * 52)
            print(f"Array Orientation      : {res['panel_direction']}")
            print(f"Optimal Fixed Tilt     : {res['fixed_tilt']}°  ({res['fixed_yield']:.1f} kWh/m² | +{res['gain_vs_flat_pct']:.1f}% vs flat)")
            print(f"2-Season Tilt Schedule : Apr–Sep: {res['apr_sep_tilt']}° | Oct–Mar: {res['oct_mar_tilt']}° (+{res['seasonal_gain_pct']:.1f}% vs fixed)")
            print(f"Dual-Axis Tracking Cap : {res['tracking_yield']:.1f} kWh/m² (+{res['tracking_gain_pct']:.1f}% vs fixed)")
            print("-" * 52 + "\n")

            plot_results(loc, res, DEFAULT_YEAR)

        except Exception as e:  # noqa: BLE001
            print(f"Error: {e}\n")


if __name__ == "__main__":
    main()