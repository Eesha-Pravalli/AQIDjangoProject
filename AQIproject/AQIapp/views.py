import os
import joblib
import numpy as np
import requests
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.conf import settings
from geopy.geocoders import Nominatim
from .aqi_calculator import calculate_overall_aqi

# === WAQI API Token ===
API_TOKEN = "b41e600687b8842df9d4772ddee114e055b8d97e"

# === Load ML model and encoders ===
MODEL_PATH = os.path.join(settings.BASE_DIR, 'city_aqi_rf.pkl')
CITY_ENCODER_PATH = os.path.join(settings.BASE_DIR, 'city_label_encoder.pkl')

try:
    model = joblib.load(MODEL_PATH)
    city_encoder = joblib.load(CITY_ENCODER_PATH)
except FileNotFoundError as e:
    model = None
    city_encoder = None
    print(f"❌ Error loading model files: {e}")


# === AQI Category (CPCB) ===
def classify_aqi(aqi):
    if aqi is None:
        return "Unavailable"
    try:
        aqi = int(round(aqi))
        if aqi <= 50:
            return "Good"
        elif aqi <= 100:
            return "Satisfactory"
        elif aqi <= 200:
            return "Moderate"
        elif aqi <= 300:
            return "Poor"
        elif aqi <= 400:
            return "Very Poor"
        elif aqi <= 500:
            return "Severe"
        else:
            return "Out of Range"
    except:
        return "Invalid AQI"


# === Authentication Views ===
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html')

def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        else:
            User.objects.create_user(username=username, email=email, password=password1)
            messages.success(request, 'Account created successfully. Please log in.')
            return redirect('login')
    return render(request, 'register.html')

def dashboard_view(request):
    return render(request, 'dashboard.html')

def logout_view(request):
    logout(request)
    return redirect('login')


# === Live AQI from WAQI API ===
def live_prediction_view(request):
    result = None

    if request.method == 'POST':
        state_input = request.POST.get('state', '').strip()
        city_input = request.POST.get('city', '').strip()

        geolocator = Nominatim(user_agent="django-aqi", timeout=10)

        # Determine location query based on city input
        if city_input:
            location_query = f"{city_input}, {state_input}"
        else:
            location_query = state_input

        try:
            location = geolocator.geocode(f"{location_query}, India")
        except Exception as e:
            result = {"error": f"⚠️ Location service error: {str(e)}"}
            return render(request, 'live_prediction.html', {'result': result})

        if location:
            lat, lon = location.latitude, location.longitude
            url = f"https://api.waqi.info/feed/geo:{lat};{lon}/?token={API_TOKEN}"

            try:
                response = requests.get(url, timeout=10)
                data = response.json()

                if data.get("status") == "ok":
                    iaqi = data["data"].get("iaqi", {})
                    location_name = data["data"]["city"]["name"]

                    key_map = {
                        'pm25': 'PM25',
                        'pm10': 'PM10',
                        'no2': 'NO2',
                        'so2': 'SO2',
                        'co': 'CO',
                        'o3': 'O3'
                    }

                    pollutants = {}
                    for key in key_map:
                        val = iaqi.get(key)
                        if val and isinstance(val.get('v'), (int, float)):
                            pollutants[key_map[key]] = val['v']

                    if not pollutants:
                        result = {"error": "⚠️ No valid pollutant data available."}
                    else:
                        aqi, dominant = calculate_overall_aqi(pollutants)
                        category = classify_aqi(aqi)

                        result = {
                            "source": "Live API (WAQI)",
                            "state_input": state_input.title(),
                            "city_input": city_input.title() if city_input else "N/A",
                            "location": location_name,
                            "aqi": round(aqi) if aqi else "Unavailable",
                            "category": category,
                            "dominant": dominant,
                            "pollutants": pollutants,
                        }
                else:
                    result = {"error": f"❌ Could not fetch AQI data for '{location_query}'."}
            except Exception as e:
                result = {"error": f"⚠️ Error fetching AQI data: {e}"}
        else:
            result = {"error": f"❌ Could not locate '{location_query}'. Please check spelling."}

    return render(request, 'live_prediction.html', {'result': result})


# === ML Model AQI Prediction View ===
def model_prediction_view(request):
    result = None

    if request.method == 'POST':
        try:
            city = request.POST.get('city').title()
            pollutants = {
                'PM25': float(request.POST.get('pm25')),
                'PM10': float(request.POST.get('pm10')),
                'NO2': float(request.POST.get('no2')),
                'SO2': float(request.POST.get('so2')),
                'CO': float(request.POST.get('co')),
                'O3': float(request.POST.get('o3')),
            }

            aqi_value, dominant = calculate_overall_aqi(pollutants)
            category = classify_aqi(aqi_value)

            result = {
                'city': city,
                'aqi_value': round(aqi_value) if aqi_value else "Unavailable",
                'predicted_category': category,
                'pollutants': pollutants,
                'dominant': dominant,
            }

        except ValueError:
            result = {'error': 'Invalid input. Please enter numeric values.'}

    return render(request, 'model_prediction.html', {'result': result})
