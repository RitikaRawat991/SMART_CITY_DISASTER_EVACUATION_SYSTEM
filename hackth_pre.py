from flask import Flask, jsonify, render_template, request, url_for, redirect, flash, session
import random
import math
import requests
from datetime import datetime
from time import time
import os
import json
import qrcode
import io
import base64

app = Flask(__name__)
# Add after the app initialization
simulation_state = {
    "current_step": 0,
    "last_step_time": time(),
    "step_duration": 3,  # reduced to 3 seconds for faster simulation
    "initialized": False,
    "active_disasters": [],
    "vehicles_deployed": False,
    "drones_deployed": False,
    "emergency_vehicles_deployed": False,
    "paths_shown": False,
    "alerts_sent": set()  # Track which disaster alerts have been sent
}

# Enhanced Data Structures
disaster_zones = [
    {
        "id": 1, 
        "name": "Flood-Prone Area", 
        "lat": 30.29438, 
        "lon": 78.05350,
        "type": "flood",
        "sensor_data": {"water_level": 0, "humidity": 0},
        "risk_level": "low",
        "last_updated": datetime.now().isoformat(),
        "affected_people": 0,
        "fatalities": 0
    },
    {
        "id": 2, 
        "name": "Forest Fire Zone", 
        "lat": 30.2217473, 
        "lon": 78.1190583,
        "type": "fire",
        "sensor_data": {"temperature": 0, "smoke_level": 0},
        "risk_level": "low",
        "last_updated": datetime.now().isoformat(),
        "affected_people": 0,
        "fatalities": 0
    },
    {
        "id": 3, 
        "name": "Earthquake Prone Area", 
        "lat": 30.3446, 
        "lon": 77.9546,
        "type": "earthquake",
        "sensor_data": {"seismic_activity": 0},
        "risk_level": "low",
        "last_updated": datetime.now().isoformat(),
        "affected_people": 0,
        "fatalities": 0
    },
    {
        "id": 4,
        "name": "Landslide Risk Zone",
        "lat": 30.3846,
        "lon": 78.1246,
        "type": "landslide",
        "sensor_data": {"soil_moisture": 0, "ground_movement": 0},
        "risk_level": "low",
        "last_updated": datetime.now().isoformat(),
        "affected_people": 0,
        "fatalities": 0
    }
]

hospitals = [
    {
        "id": 1, 
        "name": "City Emergency Hospital", 
        "lat": 30.320, 
        "lon": 78.030, 
        "beds": 50,
        "available_beds": 50,
        "specialties": ["trauma", "burns", "pediatrics"]
    },
    {
        "id": 2, 
        "name": "Green Valley Medical Center", 
        "lat": 30.340, 
        "lon": 78.010, 
        "beds": 20,
        "available_beds": 20,
        "specialties": ["general", "surgery"]
    },
    {
        "id": 3, 
        "name": "graphic era institute of medical sciences", 
        "lat": 30.349277, 
        "lon": 77.889264, 
        "beds": 35,
        "available_beds": 35,
        "specialties": ["cardiology", "neurology"]
    }
    
]

emergency_vehicles = [
    {
        "id": 1, 
        "type": "ambulance", 
        "lat": 30.290, 
        "lon": 78.000, 
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 4,
        "current_patients": 0,
        "speed": 0.0003  # Reduced from 0.0006
    },
    {
        "id": 2, 
        "type": "fire_truck", 
        "lat": 30.31981, 
        "lon": 78.04121, 
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 0,
        "current_patients": 0,
        "speed": 0.0001  # Reduced from 0.0002
    },
    {
        "id": 3, 
        "type": "police", 
        "lat": 30.26561, 
        "lon": 78.00097, 
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 0,
        "current_patients": 0,
        "speed": 0.00012  # Reduced from 0.00025
    },
    {
        "id": 4, 
        "type": "rescue", 
        "lat": 30.325, 
        "lon": 78.015, 
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 6,
        "current_patients": 0,
        "speed": 0.0002  # Reduced from 0.0004
    },
    {
        "id": 5,
        "type": "drone",
        "lat": 30.300,
        "lon": 78.000,
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [],
        "route_index": 0,
        "speed": 0.0005  # Reduced from 0.001
    },
    {
        "id": 6,
        "type": "drone",
        "lat": 30.310,
        "lon": 78.040,
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [],
        "route_index": 0,
        "speed": 0.0005  # Reduced from 0.001
    },
    {
        "id": 7,
        "type": "drone",
        "lat": 30.320,
        "lon": 78.020,
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [],
        "route_index": 0,
        "speed": 0.0005  # Reduced from 0.001
    },
    {
        "id": 8, 
        "type": "ambulance", 
        "lat": 30.349277, 
        "lon": 77.889264,
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 4,
        "current_patients": 0,
        "speed": 0.0003  # Reduced from 0.0006
    },
    {
        "id": 9, 
        "type": "rescue", 
        "lat": 30.290, 
        "lon": 78.050, 
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 6,
        "current_patients": 0,
        "speed": 0.0002  # Reduced from 0.0004
    },
    {
        "id": 10, 
        "type": "police", 
        "lat": 30.26631, 
        "lon": 78.10625, 
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [], 
        "route_index": 0,
        "capacity": 0,
        "current_patients": 0,
        "speed": 0.00012  # Reduced from 0.00025
    },
    {
        "id": 11,
        "type": "helicopter",
        "lat": 30.349277,
        "lon": 77.889264,
        "status": "standby",
        "assigned_zone": None,
        "destination": None,
        "route": [],
        "route_index": 0,
        "capacity": 8,
        "current_patients": 0,
        "speed": 0.0007,  # Reduced from 0.0015
        "base_helipad": 3  # Always based at Hospital 3
    }
]

evacuation_routes = []
traffic_lights = []
traffic_jams = []

# Add helipads
helipads = [
    {
        "id": 3,
        "name": "Hospital 3 Helipad",
        "lat": 30.349277,
        "lon": 77.889264,
        "status": "operational",
        "helicopters_available": 1
    }
]

# OSRM Routing function
def osrm_route(start_lat, start_lon, end_lat, end_lon, is_drone=False):
    if is_drone:
        # Generate a straight-line path for drones
        path = []
        steps = 10  # Number of intermediate points
        for i in range(steps + 1):
            ratio = i / steps
            lat = start_lat + (end_lat - start_lat) * ratio
            lon = start_lon + (end_lon - start_lon) * ratio
            path.append({"lat": lat, "lon": lon})
        return path
    else:
        # Use OSRM for road routes
        try:
            url = f"http://router.project-osrm.org/route/v1/driving/{start_lon},{start_lat};{end_lon},{end_lat}?overview=full&geometries=geojson"
            response = requests.get(url)
            data = response.json()
            coords = data['routes'][0]['geometry']['coordinates']
            path = [{"lat": lat, "lon": lon} for lon, lat in coords]
            return path
        except Exception as e:
            app.logger.error(f"Routing error: {e}")
            return [{"error": "Routing service unavailable"}]

# Generate traffic jams near disaster zones
def generate_traffic_jams():
    global traffic_jams
    traffic_jams = []
    
    for zone in disaster_zones:
        if zone["risk_level"] == "high":
            # Create traffic jam around the disaster zone
            for i in range(3):
                angle = random.uniform(0, 2 * math.pi)
                distance = random.uniform(0.003, 0.008)
                jam_lat = zone["lat"] + distance * math.cos(angle)
                jam_lon = zone["lon"] + distance * math.sin(angle)
                
                traffic_jams.append({
                    "id": len(traffic_jams) + 1,
                    "lat": jam_lat,
                    "lon": jam_lon,
                    "intensity": random.uniform(0.5, 1.0),  # 0.5-1.0 scale
                    "radius": random.uniform(100, 300)  # meters
                })

# Function to create alerts without Twilio
def send_disaster_alerts(disaster):
    """Mark disaster as alerted in the simulation state."""
    if disaster["id"] in simulation_state["alerts_sent"]:
        return
    
    if disaster["risk_level"] == "high":
        # Just mark this disaster as alerted
        simulation_state["alerts_sent"].add(disaster["id"])
        app.logger.info(f"Disaster {disaster['id']} marked as alerted")

# Update sensor data and risk levels
def update_sensor_data():
    for zone in disaster_zones:
        # Store the previous risk level
        previous_risk_level = zone["risk_level"]
        
        if zone["type"] == "flood":
            zone["sensor_data"]["water_level"] = random.uniform(0, 10)
            zone["sensor_data"]["humidity"] = random.uniform(30, 100)
            if zone["sensor_data"]["water_level"] > 7:
                zone["risk_level"] = "high"
                zone["affected_people"] = random.randint(5, 20)
                zone["fatalities"] = random.randint(50, 200)
            elif zone["sensor_data"]["water_level"] > 4:
                zone["risk_level"] = "medium"
                zone["affected_people"] = random.randint(1, 5)
                zone["fatalities"] = random.randint(5, 50)
            else:
                zone["risk_level"] = "low"
                zone["affected_people"] = 0
                zone["fatalities"] = 0
        elif zone["type"] == "landslide":
            zone["sensor_data"]["soil_moisture"] = random.uniform(0, 100)
            zone["sensor_data"]["ground_movement"] = random.uniform(0, 10)
            if zone["sensor_data"]["soil_moisture"] > 80 or zone["sensor_data"]["ground_movement"] > 7:
                zone["risk_level"] = "high"
                zone["affected_people"] = random.randint(10, 25)
                zone["fatalities"] = random.randint(200, 500)
            elif zone["sensor_data"]["soil_moisture"] > 60 or zone["sensor_data"]["ground_movement"] > 4:
                zone["risk_level"] = "medium"
                zone["affected_people"] = random.randint(3, 10)
                zone["fatalities"] = random.randint(50, 200)
            else:
                zone["risk_level"] = "low"
                zone["affected_people"] = 0
                zone["fatalities"] = 0
        elif zone["type"] == "fire":
            zone["sensor_data"]["temperature"] = random.uniform(20, 50)
            zone["sensor_data"]["smoke_level"] = random.uniform(0, 100)
            if zone["sensor_data"]["temperature"] > 40 or zone["sensor_data"]["smoke_level"] > 70:
                zone["risk_level"] = "high"
                zone["affected_people"] = random.randint(5, 15)
                zone["fatalities"] = random.randint(50, 200)
            elif zone["sensor_data"]["temperature"] > 35 or zone["sensor_data"]["smoke_level"] > 40:
                zone["risk_level"] = "medium"
                zone["affected_people"] = random.randint(1, 5)
                zone["fatalities"] = random.randint(5, 50)
            else:
                zone["risk_level"] = "low"
                zone["affected_people"] = 0
                zone["fatalities"] = 0
        elif zone["type"] == "earthquake":
            zone["sensor_data"]["seismic_activity"] = random.uniform(0, 10)
            if zone["sensor_data"]["seismic_activity"] > 7:
                zone["risk_level"] = "high"
                zone["affected_people"] = random.randint(10, 30)
                zone["fatalities"] = random.randint(500, 1200)
            elif zone["sensor_data"]["seismic_activity"] > 4:
                zone["risk_level"] = "medium"
                zone["affected_people"] = random.randint(3, 10)
                zone["fatalities"] = random.randint(200, 500)
            else:
                zone["risk_level"] = "low"
                zone["affected_people"] = 0
                zone["fatalities"] = 0
        
        zone["last_updated"] = datetime.now().isoformat()
        
        # Check if risk level changed to high and send alerts
        if zone["risk_level"] == "high" and previous_risk_level != "high":
            send_disaster_alerts(zone)

def handle_emergencies():
    high_risk_zones = [zone for zone in disaster_zones if zone["risk_level"] == "high"]
    
    # Handle helicopter assignments for landslides first
    landslide_zones = [zone for zone in high_risk_zones if zone["type"] == "landslide"]
    available_helicopters = [v for v in emergency_vehicles 
                           if v["type"] == "helicopter" and v["status"] == "standby"]
    
    for zone in landslide_zones:
        if available_helicopters:
            helicopter = available_helicopters.pop(0)
            assign_helicopter_to_zone(helicopter, zone)
    
    # Handle other emergencies as before
    # Find available drones
    available_drones = [v for v in emergency_vehicles if v["type"] == "drone" and v["status"] == "standby"]
    
    # Assign drones to different high-risk zones
    for i, zone in enumerate(high_risk_zones):
        if not available_drones:
            break  # No more drones available
        
        # Assign one drone to this zone
        drone = available_drones.pop(0)  # Get the next available drone
        assign_vehicle_to_zone(drone, zone, is_drone=True)

    # If there are still drones left, assign them to zones in a round-robin manner
    while available_drones and high_risk_zones:
        for zone in high_risk_zones:
            if not available_drones:
                break  # No more drones available
            
            drone = available_drones.pop(0)  # Get the next available drone
            assign_vehicle_to_zone(drone, zone, is_drone=True)

    # Assign other vehicles (ambulances, fire trucks, etc.) as before
    for zone in high_risk_zones:
        available_ambulances = [v for v in emergency_vehicles 
                              if v["type"] == "ambulance" 
                              and v["status"] == "standby"]
        available_fire_trucks = [v for v in emergency_vehicles 
                               if v["type"] == "fire_truck" 
                               and v["status"] == "standby"]
        available_police = [v for v in emergency_vehicles 
                          if v["type"] == "police" 
                          and v["status"] == "standby"]
        available_rescue = [v for v in emergency_vehicles 
                          if v["type"] == "rescue" 
                          and v["status"] == "standby"]
        
        # Assign vehicles based on disaster type
        if zone["type"] == "fire" and available_fire_trucks:
            vehicle = available_fire_trucks[0]
            assign_vehicle_to_zone(vehicle, zone)
            
        elif zone["type"] in ["flood", "earthquake"]:
            # Assign rescue vehicle first
            if available_rescue and zone["affected_people"] > 0:
                vehicle = available_rescue[0]
                assign_vehicle_to_zone(vehicle, zone)
            
            # Then assign ambulances
            if available_ambulances and zone["affected_people"] > 0:
                ambulances_needed = min(len(available_ambulances), 
                                      (zone["affected_people"] // 4) + 1)
                for i in range(ambulances_needed):
                    ambulance = available_ambulances[i]
                    assign_vehicle_to_zone(ambulance, zone)
            
        # Always send police for crowd control if available
        if available_police:
            police = available_police[0]
            assign_vehicle_to_zone(police, zone)

def assign_vehicle_to_zone(vehicle, zone, is_drone=False):
    """Helper function to assign a vehicle to a disaster zone."""
    vehicle["status"] = "responding"
    vehicle["assigned_zone"] = zone

    # Assign a destination for the vehicle
    offset_lat = random.uniform(-0.002, 0.002) if is_drone else 0
    offset_lon = random.uniform(-0.002, 0.002) if is_drone else 0
    vehicle_destination = {
        "lat": zone["lat"] + offset_lat,
        "lon": zone["lon"] + offset_lon
    }

    vehicle["destination"] = vehicle_destination
    vehicle["route"] = osrm_route(vehicle["lat"], vehicle["lon"], vehicle_destination["lat"], vehicle_destination["lon"], is_drone=is_drone)
    vehicle["route_index"] = 0

    # Assign other vehicles (ambulances, fire trucks, etc.) as before
    for zone in high_risk_zones:
        available_ambulances = [v for v in emergency_vehicles 
                              if v["type"] == "ambulance" 
                              and v["status"] == "standby"]
        available_fire_trucks = [v for v in emergency_vehicles 
                               if v["type"] == "fire_truck" 
                               and v["status"] == "standby"]
        available_police = [v for v in emergency_vehicles 
                          if v["type"] == "police" 
                          and v["status"] == "standby"]
        available_rescue = [v for v in emergency_vehicles 
                          if v["type"] == "rescue" 
                          and v["status"] == "standby"]
        
        # Assign vehicles based on disaster type
        if zone["type"] == "fire" and available_fire_trucks:
            vehicle = available_fire_trucks[0]
            vehicle["status"] = "responding"
            vehicle["assigned_zone"] = zone
            vehicle["destination"] = zone
            vehicle["route"] = osrm_route(vehicle["lat"], vehicle["lon"], 
                                        zone["lat"], zone["lon"])
            vehicle["route_index"] = 0
            
        elif zone["type"] in ["flood", "earthquake"]:
            # Assign rescue vehicle first
            if available_rescue and zone["affected_people"] > 0:
                vehicle = available_rescue[0]
                vehicle["status"] = "responding"
                vehicle["assigned_zone"] = zone
                vehicle["destination"] = zone
                vehicle["route"] = osrm_route(vehicle["lat"], vehicle["lon"], 
                                            zone["lat"], zone["lon"])
                vehicle["route_index"] = 0
            
            # Then assign ambulances
            if available_ambulances and zone["affected_people"] > 0:
                ambulances_needed = min(len(available_ambulances), 
                                      (zone["affected_people"] // 4) + 1)
                for i in range(ambulances_needed):
                    ambulance = available_ambulances[i]
                    ambulance["status"] = "responding"
                    ambulance["assigned_zone"] = zone
                    ambulance["destination"] = zone
                    ambulance["route"] = osrm_route(ambulance["lat"], ambulance["lon"], 
                                                  zone["lat"], zone["lon"])
                    ambulance["route_index"] = 0
            
        # Always send police for crowd control if available
        if available_police:
            police = available_police[0]
            police["status"] = "responding"
            police["assigned_zone"] = zone
            police["destination"] = zone
            police["route"] = osrm_route(police["lat"], police["lon"], 
                                       zone["lat"], zone["lon"])
            police["route_index"] = 0

def assign_helicopter_to_zone(helicopter, zone):
    """Special assignment function for helicopters"""
    helicopter["status"] = "responding"
    helicopter["assigned_zone"] = zone
    
    # Direct route to the disaster zone
    helicopter["route"] = [
        {"lat": helicopter["lat"], "lon": helicopter["lon"]},
        {"lat": zone["lat"], "lon": zone["lon"]}
    ]
    helicopter["route_index"] = 0
    
    # Set destination to Hospital 3 for patient transport
    hospital_3 = next((h for h in hospitals if h["id"] == 3), None)
    if hospital_3:
        helicopter["destination"] = hospital_3

# Find nearest hospital with available beds
def find_nearest_hospital(lat, lon, required_specialties=None, exclude_hospitals=None):
    if exclude_hospitals is None:
        exclude_hospitals = []
    
    # Sort hospitals by distance
    sorted_hospitals = sorted(
        [h for h in hospitals if h["id"] not in exclude_hospitals],
        key=lambda h: math.sqrt((lat - h['lat'])**2 + (lon - h['lon'])**2)
    )
    
    # First try: Find hospital with available beds and required specialties
    for hospital in sorted_hospitals:
        specialty_match = True
        if required_specialties:
            specialty_match = any(spec in hospital['specialties'] for spec in required_specialties)
            
        if hospital['available_beds'] > 0 and specialty_match:
            return hospital
    
    # Second try: Find any hospital with available beds
    for hospital in sorted_hospitals:
        if hospital['available_beds'] > 0:
            return hospital
    
    # Last resort: Return the nearest hospital regardless of bed availability
    return sorted_hospitals[0] if sorted_hospitals else None

# Move vehicle one step along its route
def move_vehicles():
    """Move vehicles along their routes with interpolation for smooth animation"""
    current_time = datetime.now().timestamp()
    
    for vehicle in emergency_vehicles:
        if not vehicle["route"] or vehicle["route_index"] >= len(vehicle["route"]):
            continue
            
        # Get current and target points
        current_point = {"lat": vehicle["lat"], "lon": vehicle["lon"]}
        target_point = vehicle["route"][vehicle["route_index"]]
        
        # Calculate distance to target
        dx = target_point["lat"] - current_point["lat"]
        dy = target_point["lon"] - current_point["lon"]
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance > 0:
            # Calculate speed based on vehicle type and conditions
            speed = vehicle["speed"]
            if vehicle["type"] != "helicopter":
                # Ground vehicles affected by traffic
                for jam in traffic_jams:
                    jam_distance = math.sqrt(
                        (current_point["lat"] - jam["lat"])**2 + 
                        (current_point["lon"] - jam["lon"])**2
                    )
                    if jam_distance < jam["radius"] / 111320:
                        speed *= (1 - jam["intensity"] * 0.7)
            
            # Smooth movement step
            step = min(speed, distance)
            vehicle["lat"] += (dx / distance) * step
            vehicle["lon"] += (dy / distance) * step
            
            # Update rotation for smoother turning
            if "rotation" not in vehicle:
                vehicle["rotation"] = math.atan2(dy, dx) * 180 / math.pi
            else:
                target_rotation = math.atan2(dy, dx) * 180 / math.pi
                current_rotation = vehicle["rotation"]
                
                # Normalize angle difference
                angle_diff = ((target_rotation - current_rotation + 180) % 360) - 180
                
                # Smooth rotation
                rotation_speed = 5  # degrees per update
                if abs(angle_diff) > rotation_speed:
                    if angle_diff > 0:
                        vehicle["rotation"] += rotation_speed
                    else:
                        vehicle["rotation"] -= rotation_speed
                else:
                    vehicle["rotation"] = target_rotation
        
        # Check if reached waypoint
        if distance < vehicle["speed"]:
            vehicle["route_index"] += 1
            
            # If reached final destination
            if vehicle["route_index"] >= len(vehicle["route"]):
                if vehicle["type"] == "helicopter":
                    handle_helicopter_arrival(vehicle)
                else:
                    handle_ground_vehicle_arrival(vehicle)

def handle_ground_vehicle_arrival(vehicle):
    if vehicle["status"] == "responding":
        vehicle["status"] = "on_scene"
        
        if vehicle["type"] in ["ambulance", "rescue"] and vehicle["assigned_zone"]:
            zone = vehicle["assigned_zone"]
            if zone["affected_people"] > 0:
                patients_to_load = min(vehicle["capacity"], zone["affected_people"])
                vehicle["current_patients"] = patients_to_load
                zone["affected_people"] -= patients_to_load
                
                # Try to find hospital with available beds
                tried_hospitals = []
                hospital = None
                
                while len(tried_hospitals) < len(hospitals):
                    hospital = find_nearest_hospital(
                        vehicle["lat"], vehicle["lon"],
                        ["trauma"] if zone["type"] in ["earthquake", "fire"] else None,
                        exclude_hospitals=tried_hospitals
                    )
                    
                    if hospital and hospital["available_beds"] >= vehicle["current_patients"]:
                        break
                    
                    if hospital:
                        tried_hospitals.append(hospital["id"])
                    hospital = None
                
                if hospital:
                    vehicle["destination"] = hospital
                    vehicle["route"] = osrm_route(vehicle["lat"], vehicle["lon"],
                                              hospital["lat"], hospital["lon"])
                    vehicle["route_index"] = 0
                    vehicle["status"] = "transporting"
                else:
                    # If no hospital found, return to nearest hospital anyway
                    hospital = find_nearest_hospital(vehicle["lat"], vehicle["lon"])
                    vehicle["destination"] = hospital
                    vehicle["route"] = osrm_route(vehicle["lat"], vehicle["lon"],
                                              hospital["lat"], hospital["lon"])
                    vehicle["route_index"] = 0
                    vehicle["status"] = "transporting"
    
    elif vehicle["status"] == "transporting":
        hospital = vehicle["destination"]
        if hospital:
            if hospital["available_beds"] > 0:
                hospital["available_beds"] -= vehicle["current_patients"]
                if hospital["available_beds"] < 0:
                    hospital["available_beds"] = 0
            vehicle["current_patients"] = 0
        
        vehicle["status"] = "standby"
        vehicle["assigned_zone"] = None
        vehicle["destination"] = None
        vehicle["route"] = []
        vehicle["route_index"] = 0

def handle_helicopter_arrival(helicopter):
    """Handle helicopter arrival at different destinations"""
    if helicopter["status"] == "responding":
        # At disaster zone
        helicopter["status"] = "on_scene"
        zone = helicopter["assigned_zone"]
        
        if zone and zone["affected_people"] > 0:
            # Load patients
            patients_to_load = min(helicopter["capacity"], zone["affected_people"])
            helicopter["current_patients"] = patients_to_load
            zone["affected_people"] -= patients_to_load
            
            # Always set route to Hospital 3
            hospital_3 = next((h for h in hospitals if h["id"] == 3), None)
            if hospital_3:
                helicopter["destination"] = hospital_3
                helicopter["route"] = [
                    {"lat": helicopter["lat"], "lon": helicopter["lon"]},
                    {"lat": hospital_3["lat"], "lon": hospital_3["lon"]}
                ]
                helicopter["route_index"] = 0
                helicopter["status"] = "transporting"
    
    elif helicopter["status"] == "transporting":
        # At hospital - drop off patients
        hospital = helicopter["destination"]
        if hospital:
            hospital["available_beds"] -= helicopter["current_patients"]
            if hospital["available_beds"] < 0:
                hospital["available_beds"] = 0
            helicopter["current_patients"] = 0
        
        # Reset helicopter to standby at Hospital 3
        helicopter["status"] = "standby"
        helicopter["assigned_zone"] = None
        helicopter["destination"] = None
        helicopter["route"] = []
        helicopter["route_index"] = 0
        helicopter["lat"] = 30.349277  # Hospital 3 coordinates
        helicopter["lon"] = 77.889264

# Generate evacuation routes
def generate_evacuation_routes():
    global evacuation_routes
    evacuation_routes = []
    
    for zone in disaster_zones:
        if zone["risk_level"] in ["high", "medium"]:
            # Find safe locations (opposite direction from hospitals)
            safe_lat = zone["lat"] + 0.02
            safe_lon = zone["lon"] + 0.02
            
            # Generate multiple routes from danger zone to safe location
            route1 = osrm_route(zone["lat"], zone["lon"], safe_lat, safe_lon)
            route2 = osrm_route(zone["lat"]-0.005, zone["lon"]-0.005, safe_lat, safe_lon)
            
            evacuation_routes.append({
                "zone_id": zone["id"],
                "routes": [route1, route2],
                "generated_at": datetime.now().isoformat()
            })

# Update traffic lights for emergency routes
def update_traffic_lights():
    global traffic_lights
    
    # Simulate traffic lights along main routes
    traffic_lights = [
        {"id": 1, "lat": 30.310, "lon": 78.015, "status": "red", "timer": 0},
        {"id": 2, "lat": 30.320, "lon": 78.025, "status": "green", "timer": 0},
        {"id": 3, "lat": 30.330, "lon": 78.035, "status": "red", "timer": 0}
    ]
    
    # Update traffic light timers
    for light in traffic_lights:
        light["timer"] += 1
        if light["timer"] >= 10:  # Change light every 10 updates
            light["status"] = "green" if light["status"] == "red" else "red"
            light["timer"] = 0
    
    # If any emergency vehicle is responding, set lights to green along their route
    responding_vehicles = [v for v in emergency_vehicles if v["status"] in ["responding", "transporting"]]
    
    for vehicle in responding_vehicles:
        for light in traffic_lights:
            # Simple check if light is near any point in the vehicle's route
            for point in vehicle["route"]:
                dist = math.sqrt((point["lat"] - light["lat"])**2 + (point["lon"] - light["lon"])**2)
                if dist < 0.005:  # Within ~500m
                    light["status"] = "green"
                    light["timer"] = 0  # Reset timer to keep it green longer

def update_hospital_beds_automatically():
    """Simulate real-time changes in hospital bed occupancy"""
    for hospital in hospitals:
        # Random chance of bed occupancy change
        if random.random() < 0.3:  # 30% chance of change
            # Determine if it's admission or discharge
            is_admission = random.random() < 0.5
            
            if is_admission and hospital["available_beds"] > 0:
                # Simulate new patient admission
                change = random.randint(1, min(3, hospital["available_beds"]))
                hospital["available_beds"] = max(0, hospital["available_beds"] - change)
            elif not is_admission and hospital["available_beds"] < hospital["beds"]:
                # Simulate patient discharge
                change = random.randint(1, min(3, hospital["beds"] - hospital["available_beds"]))
                hospital["available_beds"] = min(hospital["beds"], hospital["available_beds"] + change)

@app.route('/')
def index():
    return render_template('index.html')

# Add notification routes
@app.route('/notifications')
def view_notifications():
    return render_template(
        'notifications.html',
        notifications=notifications,
        current_time=datetime.now().isoformat()
    )

@app.route('/notifications/<int:notification_id>/mark-read')
def mark_notification_read(notification_id):
    for notification in notifications:
        if notification["id"] == notification_id:
            notification["read"] = True
            break
    return redirect(url_for('view_notifications'))

# Add notification count to all responses
@app.context_processor
def inject_notification_count():
    unread_count = sum(1 for n in notifications if not n["read"])
    return dict(notification_count=unread_count)

@app.route('/api/reset')
def reset_simulation():
    global simulation_state, notifications
    simulation_state = {
        "current_step": 0,
        "last_step_time": time(),
        "step_duration": 3,
        "initialized": False,
        "active_disasters": [],
        "vehicles_deployed": False,
        "drones_deployed": False,
        "emergency_vehicles_deployed": False,
        "paths_shown": False,
        "alerts_sent": set()
    }
    notifications = []
    return jsonify({"status": "success"})

@app.route('/api/data')
def get_data():
    global simulation_state
    current_time = time()
    
    # Initialize if not already done
    if not simulation_state["initialized"]:
        simulation_state["initialized"] = True
        simulation_state["last_step_time"] = current_time
    
    # Check if it's time for next step
    if current_time - simulation_state["last_step_time"] >= simulation_state["step_duration"]:
        simulation_state["current_step"] += 1
        simulation_state["last_step_time"] = current_time
        
        # Add new disaster zone
        if simulation_state["current_step"] <= len(disaster_zones):
            if len(simulation_state["active_disasters"]) < len(disaster_zones):
                simulation_state["active_disasters"].append(
                    disaster_zones[len(simulation_state["active_disasters"])]
                )
        
        # Deploy vehicles after all disasters are shown
        elif simulation_state["current_step"] == len(disaster_zones) + 1:
            simulation_state["vehicles_deployed"] = True
        elif simulation_state["current_step"] == len(disaster_zones) + 2:
            simulation_state["drones_deployed"] = True
        elif simulation_state["current_step"] == len(disaster_zones) + 3:
            simulation_state["emergency_vehicles_deployed"] = True
    
    # Prepare response data
    response_data = {
        "simulation_step": simulation_state["current_step"],
        "hospitals": hospitals,
        "disaster_zones": simulation_state["active_disasters"],
        "emergency_vehicles": [],
        "evacuation_routes": [],
        "traffic_lights": [],
        "traffic_jams": [],
        "helipads": helipads,
        "last_updated": datetime.now().isoformat(),
        "show_alert": simulation_state["current_step"] == len(disaster_zones) + 1
    }
    
    # Add vehicles based on deployment state
    if simulation_state["vehicles_deployed"]:
        if simulation_state["drones_deployed"]:
            response_data["emergency_vehicles"].extend(
                [v for v in emergency_vehicles if v["type"] == "drone"]
            )
        if simulation_state["emergency_vehicles_deployed"]:
            response_data["emergency_vehicles"].extend(
                [v for v in emergency_vehicles if v["type"] != "drone"]
            )
            
            # Update vehicle states only after deployment
            update_sensor_data()
            generate_traffic_jams()
            handle_emergencies()
            move_vehicles()
            
            # Add traffic and route information
            response_data["evacuation_routes"] = evacuation_routes
            response_data["traffic_lights"] = traffic_lights
            response_data["traffic_jams"] = traffic_jams
    
    return jsonify(response_data)

@app.route('/api/simulate_disaster/<int:zone_id>')
def simulate_disaster(zone_id):
    zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
    if zone:
        if zone["type"] == "landslide":
            zone["sensor_data"]["soil_moisture"] = 90
            zone["sensor_data"]["ground_movement"] = 8.5
            zone["affected_people"] = random.randint(10, 25)
        elif zone["type"] == "flood":
            zone["sensor_data"]["water_level"] = 8.5
            zone["sensor_data"]["humidity"] = 95
            zone["affected_people"] = random.randint(5, 20)
        elif zone["type"] == "fire":
            zone["sensor_data"]["temperature"] = 45
            zone["sensor_data"]["smoke_level"] = 80
            zone["affected_people"] = random.randint(5, 15)
        elif zone["type"] == "earthquake":
            zone["sensor_data"]["seismic_activity"] = 8.5
            zone["affected_people"] = random.randint(10, 30)
            
        zone["risk_level"] = "high"
        zone["last_updated"] = datetime.now().isoformat()
        
        # Reset simulation state to trigger re-deployment
        global simulation_state
        simulation_state["vehicles_deployed"] = True
        simulation_state["drones_deployed"] = True
        simulation_state["emergency_vehicles_deployed"] = True
        
        return jsonify({"status": "success", "zone": zone})
    return jsonify({"status": "error", "message": "Zone not found"}), 404

@app.route('/api/update_hospital_beds/<int:hospital_id>', methods=['POST'])
def update_hospital_beds(hospital_id):
    try:
        hospital = next((h for h in hospitals if h["id"] == hospital_id), None)
        if not hospital:
            return jsonify({"status": "error", "message": "Hospital not found"}), 404

        # Get the change in bed count from the request
        data = request.get_json()
        change = data.get('change', 0)  # Can be positive or negative
        
        # Calculate new bed counts
        new_total = max(0, hospital["beds"] + change)
        new_available = max(0, hospital["available_beds"] + change)
        
        # Update the hospital data
        hospital["beds"] = new_total
        hospital["available_beds"] = new_available
        
        return jsonify({
            "status": "success",
            "hospital": hospital,
            "message": f"Updated bed count for {hospital['name']}"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/sensor_data')
def get_sensor_data():
    # Update sensor readings for all active simulations
    for zone_id in list(simulation_state["warning_countdown"].keys()):
        if simulate_sensor_readings(zone_id):
            # If True is returned, trigger the actual disaster
            trigger_disaster(zone_id)
            
    return jsonify({
        "sensor_data": simulation_state["iot_data"].current_readings,
        "warning_zones": simulation_state["warning_zones"],
        "active_disasters": [z["id"] for z in simulation_state["active_disasters"]]
    })

def trigger_disaster(zone_id):
    """Actually trigger the disaster after warning period"""
    zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
    if zone:
        if zone["type"] == "landslide":
            zone["sensor_data"]["soil_moisture"] = 90
            zone["sensor_data"]["ground_movement"] = 8.5
            zone["affected_people"] = random.randint(10, 25)
        elif zone["type"] == "flood":
            zone["sensor_data"]["water_level"] = 8.5
            zone["sensor_data"]["humidity"] = 95
            zone["affected_people"] = random.randint(5, 20)
        elif zone["type"] == "fire":
            zone["sensor_data"]["temperature"] = 45
            zone["sensor_data"]["smoke_level"] = 80
            zone["affected_people"] = random.randint(5, 15)
        elif zone["type"] == "earthquake":
            zone["sensor_data"]["seismic_activity"] = 8.5
            zone["affected_people"] = random.randint(10, 30)
            
        zone["risk_level"] = "high"
        zone["last_updated"] = datetime.now().isoformat()
        
        if zone not in simulation_state["active_disasters"]:
            simulation_state["active_disasters"].append(zone)
        
        # Clean up warning state
        if zone_id in simulation_state["warning_countdown"]:
            del simulation_state["warning_countdown"][zone_id]
        if zone_id in simulation_state["warning_zones"]:
            simulation_state["warning_zones"].remove(zone_id)

# Add mobile alert route
@app.route('/mobile/alert')
def mobile_alert():
    # Get disasters to display
    high_risk_disasters = [d for d in disaster_zones if d["risk_level"] == "high"]
    
    return render_template(
        'mobile_alert.html',
        disasters=high_risk_disasters,
        current_time=datetime.now().isoformat(),
        notifications=notifications
    )

# Add API to get notification data for mobile or other clients
@app.route('/api/notifications')
def get_notifications():
    return jsonify({
        "notifications": notifications,
        "unread_count": sum(1 for n in notifications if not n["read"])
    })

# Add mobile route route
@app.route('/mobile/route')
def mobile_route():
    # Get user location from query parameters or use default
    user_lat = float(request.args.get('lat', 30.3))
    user_lon = float(request.args.get('lon', 78.0))
    
    # Get disaster ID if provided
    disaster_id = request.args.get('disaster_id')
    disaster = None
    
    if disaster_id:
        # Find the disaster by ID
        disaster = next((d for d in disaster_zones if str(d["id"]) == disaster_id), None)
    
    # Find the nearest safe location or hospital
    safe_location = find_nearest_safe_location(user_lat, user_lon, disaster)
    
    # Calculate route to safe location if found
    route = None
    if safe_location:
        route = osrm_route(user_lat, user_lon, safe_location["lat"], safe_location["lon"])
    
    return render_template(
        'mobile_route.html',
        user_lat=user_lat,
        user_lon=user_lon,
        disaster=disaster,
        safe_location=safe_location,
        route=route
    )

# Find nearest safe location (hospital or evacuation point)
def find_nearest_safe_location(user_lat, user_lon, disaster=None):
    """Find the nearest safe location given user coordinates and disaster details."""
    # Combine hospitals and any other safe locations
    safe_locations = hospitals.copy()
    
    # Add more safe locations if needed
    # For example, evacuation centers could be added here
    
    # If disaster is provided, exclude locations in the disaster zone
    if disaster:
        disaster_radius = 0.02  # Approximately 2km in coordinates
        safe_locations = [
            loc for loc in safe_locations 
            if math.sqrt((loc["lat"] - disaster["lat"])**2 + (loc["lon"] - disaster["lon"])**2) > disaster_radius
        ]
    
    if not safe_locations:
        return None
    
    # Sort by distance to user
    safe_locations.sort(key=lambda loc: math.sqrt((user_lat - loc["lat"])**2 + (user_lon - loc["lon"])**2))
    
    # Format the safe location with type and capacity
    safe_location = safe_locations[0].copy()
    safe_location["type"] = "hospital"
    safe_location["capacity"] = safe_location["available_beds"]
    
    return safe_location

# Add function to calculate route from user to safe location
def osrm_route(start_lat, start_lon, end_lat, end_lon):
    """Calculate route between two points using OSRM or fallback to direct path."""
    try:
        # In a full implementation, you would use the OSRM service:
        # osrm_url = f"http://router.project-osrm.org/route/v1/driving/{start_lon},{start_lat};{end_lon},{end_lat}?overview=full&geometries=geojson"
        # response = requests.get(osrm_url)
        # if response.status_code == 200:
        #     data = response.json()
        #     route = data['routes'][0]['geometry']['coordinates']
        #     # Convert [lon, lat] to [lat, lon] format
        #     route = [{"lat": point[1], "lon": point[0]} for point in route]
        #     return route
        
        # For this demo, create a simple direct path with a few points
        # (since we may not have internet or OSRM may be unavailable)
        route = []
        steps = 10  # Number of points in the route
        
        for i in range(steps + 1):
            # Calculate intermediate points
            progress = i / steps
            lat = start_lat + (end_lat - start_lat) * progress
            lon = start_lon + (end_lon - start_lon) * progress
            
            # Add some slight variation for a more realistic path
            if 0 < i < steps:
                # Add slight randomness to middle points
                lat += random.uniform(-0.001, 0.001)
                lon += random.uniform(-0.001, 0.001)
                
            route.append({"lat": lat, "lon": lon})
            
        return route
        
    except Exception as e:
        app.logger.error(f"Error calculating route: {str(e)}")
        # Fallback to direct line
        return [
            {"lat": start_lat, "lon": start_lon},
            {"lat": end_lat, "lon": end_lon}
        ]

@app.route('/api/simulate_high_risk/<int:zone_id>')
def simulate_high_risk(zone_id):
    """Simulate a high-risk disaster for testing notifications."""
    zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
    if zone:
        # Store the previous risk level
        previous_risk_level = zone["risk_level"]
        
        # Set disaster to high risk
        if zone["type"] == "landslide":
            zone["sensor_data"]["soil_moisture"] = 90
            zone["sensor_data"]["ground_movement"] = 8.5
            zone["affected_people"] = random.randint(10, 25)
            zone["fatalities"] = random.randint(200, 500)
        elif zone["type"] == "flood":
            zone["sensor_data"]["water_level"] = 8.5
            zone["sensor_data"]["humidity"] = 95
            zone["affected_people"] = random.randint(5, 20)
            zone["fatalities"] = random.randint(50, 200)
        elif zone["type"] == "fire":
            zone["sensor_data"]["temperature"] = 45
            zone["sensor_data"]["smoke_level"] = 80
            zone["affected_people"] = random.randint(5, 15)
            zone["fatalities"] = random.randint(50, 200)
        elif zone["type"] == "earthquake":
            zone["sensor_data"]["seismic_activity"] = 8.5
            zone["affected_people"] = random.randint(10, 30)
            zone["fatalities"] = random.randint(500, 1200)
            
        zone["risk_level"] = "high"
        zone["last_updated"] = datetime.now().isoformat()
        
        # Trigger alert if risk level changed to high
        if previous_risk_level != "high":
            send_disaster_alerts(zone)
            
        # Add to active disasters if not already there
        if zone not in simulation_state["active_disasters"]:
            simulation_state["active_disasters"].append(zone)
        
        return jsonify({
            "status": "success", 
            "message": f"Simulated high-risk {zone['type']} disaster at {zone['name']}",
            "zone": zone
        })
    
    return jsonify({"status": "error", "message": "Zone not found"}), 404

# Add QR code generator route
@app.route('/qr_code')
def generate_qr_code():
    """Generate a QR code that links to the mobile alert view."""
    # Get base URL
    base_url = request.host_url.rstrip('/')
    
    # Create the alert URL
    alert_url = f"{base_url}/mobile/alert"
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(alert_url)
    qr.make(fit=True)
    
    # Create an image from the QR code
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save the image to a bytes buffer
    buffer = io.BytesIO()
    img.save(buffer)
    buffer.seek(0)
    
    # Encode the image as base64
    img_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return render_template(
        'qr_code.html',
        qr_code=img_str,
        alert_url=alert_url,
        phone_number=DEFAULT_PHONE
    )

# Add route to update default phone number
@app.route('/update_phone', methods=['POST'])
def update_phone():
    """Update the default phone number for alerts."""
    global DEFAULT_PHONE
    
    phone = request.form.get('phone')
    if phone:
        DEFAULT_PHONE = phone
        return jsonify({"status": "success", "message": f"Phone number updated to {phone}"})
    
    return jsonify({"status": "error", "message": "No phone number provided"})

# Add direct phone send feature
@app.route('/send_to_phone/<int:notification_id>')
def send_to_phone(notification_id):
    """Send a specific notification to the default phone number."""
    notification = next((n for n in notifications if n["id"] == notification_id), None)
    
    if not notification:
        return jsonify({"status": "error", "message": "Notification not found"})
    
    # Generate the alert URL
    base_url = request.host_url.rstrip('/')
    alert_url = f"{base_url}/mobile/route?disaster_id={notification['id']}"
    
    # For now, just show a message that would be sent
    return render_template(
        'send_confirmation.html',
        phone=DEFAULT_PHONE,
        notification=notification,
        alert_url=alert_url
    )

if __name__ == '__main__':
    app.run(debug=True)