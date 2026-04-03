import pandas as pd
from sklearn.tree import DecisionTreeRegressor
import pickle

#  sample dataset
data = {
    "age": [1,2,3,4,5],
    "km": [5000,15000,30000,50000,70000],
    "fast_charging": [0,1,2,2,2],
    "cycles": [2,3,4,5,6],
    "charge_level": [80,75,70,65,60],
    "overnight": [0,1,1,1,1],
    "driving_style": [0,0,1,1,1],
    "range_drop": [2,5,10,15,25],
    "drain_speed": [0,0,1,1,1],
    "charge_time": [0,0,1,1,1],
    "health": [95,90,80,65,50]   # TARGET
}

df = pd.DataFrame(data)

X = df.drop("health", axis=1)
y = df["health"]

#  Use Decision Tree 
model = DecisionTreeRegressor()
model.fit(X, y)

#  SAVE MODEL
pickle.dump(model, open("battery_model/model.pkl", "wb"))

print("Model trained & saved successfully")
