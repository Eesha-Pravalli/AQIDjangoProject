import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import joblib

# Load dataset
df = pd.read_csv("city_day_filtered.csv")

# Clean data
df = df.dropna(subset=['City', 'PM2.5','PM10','NO2','SO2','CO','O3','AQI'])

# Encode city
city_encoder = LabelEncoder()
df['City_Encoded'] = city_encoder.fit_transform(df['City'])

# Features and target
X = df[['City_Encoded', 'PM2.5','PM10','NO2','SO2','CO','O3']]
y = df['AQI']  # ➤ Regression target: AQI value

# Train model
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Save model and encoder
joblib.dump(model, 'city_aqi_regressor.pkl')
joblib.dump(city_encoder, 'city_label_encoder.pkl')

print('✅ Regressor model and encoder saved successfully.')
