# aqi_calculator.py

# CPCB Breakpoints for 24-hr average (simplified for common pollutants)
CPCB_BREAKPOINTS = {
    "PM25": [(0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200), (91, 120, 201, 300),
             (121, 250, 301, 400), (251, 350, 401, 500)],
    "PM10": [(0, 50, 0, 50), (51, 100, 51, 100), (101, 250, 101, 200), (251, 350, 201, 300),
             (351, 430, 301, 400), (431, 500, 401, 500)],
    "NO2": [(0, 40, 0, 50), (41, 80, 51, 100), (81, 180, 101, 200), (181, 280, 201, 300),
            (281, 400, 301, 400), (401, 500, 401, 500)],
    "SO2": [(0, 40, 0, 50), (41, 80, 51, 100), (81, 380, 101, 200), (381, 800, 201, 300),
            (801, 1600, 301, 400), (1601, 2000, 401, 500)],
    "CO": [(0, 1, 0, 50), (1.1, 2, 51, 100), (2.1, 10, 101, 200), (10.1, 17, 201, 300),
           (17.1, 34, 301, 400), (34.1, 50, 401, 500)],
    "O3": [(0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300),
           (209, 748, 301, 400), (749, 1000, 401, 500)]
}


def calculate_individual_aqi(concentration, breakpoints):
    for (bp_lo, bp_hi, aqi_lo, aqi_hi) in breakpoints:
        if bp_lo <= concentration <= bp_hi:
            return ((aqi_hi - aqi_lo) / (bp_hi - bp_lo)) * (concentration - bp_lo) + aqi_lo
    return None  # out of range


def calculate_overall_aqi(pollutants):
    aqi_values = {}
    for pollutant, value in pollutants.items():
        if pollutant in CPCB_BREAKPOINTS:
            aqi = calculate_individual_aqi(value, CPCB_BREAKPOINTS[pollutant])
            if aqi is not None:
                aqi_values[pollutant] = round(aqi)

    if not aqi_values:
        return None, None

    # Return overall AQI and dominant pollutant
    dominant = max(aqi_values, key=aqi_values.get)
    return aqi_values[dominant], dominant
