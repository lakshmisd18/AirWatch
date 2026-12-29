
from src.area_air_quality import (
    BENGALURU_AREAS,
    get_bengaluru_area_readings,
    get_area_aqi,
)

import pandas as pd

print("\n========================================")
print("       AIRWATCH AREA AQI TEST")
print("========================================")

print("\n1. Testing neighbourhood coordinates...")

for area, coordinates in BENGALURU_AREAS.items():
    print(f"{area}: {coordinates}")

print("\n2. Fetching live AQI for all areas...")

try:
    get_area_aqi.clear()
    dataframe, errors = get_bengaluru_area_readings()

    if dataframe.empty:
        print("\nFAILED: No AQI readings retrieved.")
    else:
        print("\nSUCCESS: AQI readings retrieved.")
        print("\nAREA-WISE AQI RESULTS")

        print(
            dataframe[
                ["Area", "US AQI", "Category", "PM2.5", "PM10"]
            ].to_string(index=False)
        )

        valid = dataframe.dropna(subset=["US AQI"])

        print("\n3. Testing highest and lowest AQI...")

        if not valid.empty:
            highest = valid.loc[valid["US AQI"].idxmax()]
            lowest = valid.loc[valid["US AQI"].idxmin()]

            print(
                f"\nHighest AQI: {highest['Area']} "
                f"({highest['US AQI']:.1f})"
            )

            print(
                f"Lowest AQI: {lowest['Area']} "
                f"({lowest['US AQI']:.1f})"
            )

            print("\nSUCCESS: Area comparison completed.")

        else:
            print("FAILED: No valid AQI values.")

        if errors:
            print("\nSome areas could not be retrieved:")
            for error in errors:
                print(error)

        dataframe.to_csv(
            "AirWatch_Area_AQI_Test_Results.csv",
            index=False
        )

        print(
            "\nResults saved to AirWatch_Area_AQI_Test_Results.csv"
        )

except Exception as error:
    print("\nTEST FAILED:")
    print(error)

print("\n========================================")
print("          AREA AQI TEST FINISHED")
print("========================================")
