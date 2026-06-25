"""
Weather MCP Server

This script implements a lightweight Model Context Protocol (MCP) server
using the FastMCP library. It exposes a single tool: `get_weather(city: str)`.
It queries Open-Meteo's geocoding and forecast APIs to return current weather
data for any city in the world without requiring an API key.

To run this server in stdio mode (used by the client):
    python weather_mcp.py
"""

from mcp.server.fastmcp import FastMCP
import requests

# Initialize FastMCP server
mcp = FastMCP("WeatherService")

# WMO Weather Codes mapping for farmer-friendly descriptions
WEATHER_CODES = {
    0: "Clear sky ☀️",
    1: "Mainly clear 🌤️", 
    2: "Partly cloudy ⛅", 
    3: "Overcast ☁️",
    45: "Foggy 🌫️", 
    48: "Depositing rime fog 🌫️",
    51: "Light drizzle 🌧️", 
    53: "Moderate drizzle 🌧️", 
    55: "Dense drizzle 🌧️",
    61: "Slight rain 🌦️", 
    63: "Moderate rain 🌧️", 
    65: "Heavy rain 🌧️🌧️",
    71: "Slight snow fall ❄️", 
    73: "Moderate snow fall ❄️", 
    75: "Heavy snow fall ❄️❄️",
    80: "Slight rain showers 🌦️", 
    81: "Moderate rain showers 🌧️", 
    82: "Violent rain showers 🌧️🌧️",
    95: "Thunderstorm ⛈️",
    96: "Thunderstorm with slight hail ⛈️🌨️",
    99: "Thunderstorm with heavy hail ⛈️🌨️"
}

def get_weather_description(code: int) -> str:
    """Helper to translate WMO weather codes into plain English."""
    return WEATHER_CODES.get(code, "Unknown weather condition")

@mcp.tool()
def get_weather(city: str) -> str:
    """
    Fetch the current weather details for a given city.
    
    Args:
        city (str): The name of the city (e.g., 'London', 'Nairobi').
        
    Returns:
        str: A clean, text-based weather report or an error message.
    """
    if not city or not city.strip():
        return "Error: City name cannot be empty."

    city = city.strip()
    try:
        # Step 1: Geocode city name to get latitude and longitude
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json"
        geo_response = requests.get(geo_url, timeout=10)
        
        if geo_response.status_code != 200:
            return f"Error: Geocoding service failed (HTTP {geo_response.status_code})."
            
        geo_data = geo_response.json()
        results = geo_data.get("results")
        if not results:
            return f"Error: Could not find coordinates for city '{city}'."

        location = results[0]
        lat = location["latitude"]
        lon = location["longitude"]
        name = location["name"]
        country = location.get("country", "Unknown Country")
        admin_area = location.get("admin1", "")

        # Step 2: Fetch current weather for coordinates
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        weather_response = requests.get(weather_url, timeout=10)
        
        if weather_response.status_code != 200:
            return f"Error: Weather service failed (HTTP {weather_response.status_code})."
            
        weather_data = weather_response.json()
        current = weather_data.get("current_weather")
        if not current:
            return "Error: Could not parse current weather data."

        temp = current.get("temperature")
        windspeed = current.get("windspeed")
        weather_code = current.get("weathercode", -1)
        weather_desc = get_weather_description(weather_code)

        # Build clean response text
        location_str = f"{name}, {admin_area}, {country}" if admin_area else f"{name}, {country}"
        report = (
            f"Location: {location_str}\n"
            f"Temperature: {temp}°C\n"
            f"Wind Speed: {windspeed} km/h\n"
            f"Condition: {weather_desc}\n"
        )
        return report

    except requests.RequestException as e:
        return f"Error connecting to weather APIs: {str(e)}"
    except Exception as e:
        return f"An unexpected error occurred: {str(e)}"

if __name__ == "__main__":
    mcp.run()
