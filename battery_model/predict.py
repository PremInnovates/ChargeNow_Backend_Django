import pickle
import pandas as pd

# Load model
model = pickle.load(open("battery_model/model.pkl", "rb"))


# ================= RECOMMENDATION =================
def get_recommendations(health):
    if health < 40:
        return "Battery is in critical condition. Consider replacing it immediately."

    elif health < 60:
        return "Battery health is low. Avoid fast charging and get battery checked."

    elif health < 80:
        return "Avoid frequent fast charging. Maintain charge between 20% - 80%."

    else:
        return "Battery is in excellent condition. Continue good charging habits."


# ================= STATUS =================
def get_status(health):
    if health >= 80:
        return "Good Battery"
    elif health >= 60:
        return "Average Battery"
    elif health >= 40:
        return "Poor Battery"
    else:
        return "Critical Battery"


# ================= PREDICT FUNCTION =================
def predict_battery(data):
    try:
        # Convert categorical values to numbers
        fast_charging_map = {"Low": 0, "Medium": 1, "High": 2}
        yes_no_map = {"No": 0, "Yes": 1}
        driving_map = {"Normal": 0, "Aggressive": 1}
        drain_map = {"Normal": 0, "Fast": 1}

        # Create DataFrame (IMPORTANT FIX)
        input_df = pd.DataFrame([{
            "age": float(data.get('age', 0)),
            "km": float(data.get('km', 0)),
            "fast_charging": fast_charging_map.get(data.get('fast_charging'), 0),
            "cycles": float(data.get('cycles', 0)),
            "charge_level": float(data.get('charge_level', 0)),
            "overnight": yes_no_map.get(data.get('overnight'), 0),
            "driving_style": driving_map.get(data.get('driving_style'), 0),
            "range_drop": float(data.get('range_drop', 0)),
            "drain_speed": drain_map.get(data.get('drain_speed'), 0),
            "charge_time": yes_no_map.get(data.get('charge_time'), 0),
        }])

        # Prediction
        prediction = model.predict(input_df)[0]

        # Clamp value (safety)
        prediction = max(0, min(100, prediction))

        return {
            "health_percentage": round(prediction, 2),
            "status": get_status(prediction),
            "recommendation": get_recommendations(prediction)
        }

    except Exception as e:
        return {
            "error": str(e)
        }
