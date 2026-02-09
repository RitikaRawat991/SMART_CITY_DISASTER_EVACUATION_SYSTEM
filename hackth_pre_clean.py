from flask import Flask, jsonify, render_template, request
import random
import math
import requests
from datetime import datetime
from time import time
import os
import io
import base64
from heapq import heappush, heappop

app = Flask(__name__)
app.secret_key = os.urandom(24)  # For flash messages and session

# Default phone number for alerts
DEFAULT_PHONE = "+918755354252"  # Replace with your actual phone number

# User phone numbers for mobile alerts
EMERGENCY_CONTACTS = [
    "+918755354252",  # Replace with actual phone number 1
    "+918755354252",  # Replace with actual phone number 2 
    "+918755354252",  # Replace with actual phone number 3
    "+918755354252",  # Replace with actual phone number 4
]

# Simulation state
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
    "alerts_sent": set(),
    "warning_countdown": {},  # {zone_id: seconds_remaining}
    "warning_zones": set(),   # Set of zone IDs in warning state
    "iot_data": {"current_readings": {}}
}

# Data structures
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
        "speed": 0.0003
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
        "speed": 0.0001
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
        "speed": 0.00012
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
        "speed": 0.0002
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
        "speed": 0.0005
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
        "speed": 0.0005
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
        "speed": 0.0005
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
        "speed": 0.0003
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
        "speed": 0.0002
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
        "speed": 0.00012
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
        "speed": 0.0007,
        "base_helipad": 3
    }
]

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

evacuation_routes = []
traffic_lights = []
traffic_jams = []

# Graph for Dijkstra's algorithm
graph = {
    'nodes': [],
    'edges': {}
}

def initialize_graph():
    global graph
    graph['nodes'] = []
    graph['edges'] = {}

    # Add disaster zones as nodes
    for zone in disaster_zones:
        graph['nodes'].append({'id': f"zone_{zone['id']}", 'lat': zone['lat'], 'lon': zone['lon']})

    # Add hospitals as nodes
    for hospital in hospitals:
        graph['nodes'].append({'id': f"hospital_{hospital['id']}", 'lat': hospital['lat'], 'lon': hospital['lon']})

    # Add helipads as nodes
    for helipad in helipads:
        graph['nodes'].append({'id': f"helipad_{helipad['id']}", 'lat': helipad['lat'], 'lon': helipad['lon']})

    # Add emergency vehicles' initial positions as nodes
    for vehicle in emergency_vehicles:
        graph['nodes'].append({'id': f"vehicle_{vehicle['id']}", 'lat': vehicle['lat'], 'lon': vehicle['lon']})

    # Add intermediate waypoints
    lat_min, lat_max = 30.2, 30.4
    lon_min, lon_max = 77.8, 78.2
    grid_step = 0.01
    for lat in range(int(lat_min * 100), int(lat_max * 100), int(grid_step * 100)):
        for lon in range(int(lon_min * 100), int(lon_max * 100), int(grid_step * 100)):
            lat = lat / 100.0
            lon = lon / 100.0
            graph['nodes'].append({'id': f"waypoint_{lat}_{lon}", 'lat': lat, 'lon': lon})

    # Initialize edges
    for node in graph['nodes']:
        graph['edges'][node['id']] = []

    # Connect nodes
    max_distance = 0.02
    for i, node1 in enumerate(graph['nodes']):
        for j, node2 in enumerate(graph['nodes']):
            if i >= j:
                continue
            dist = math.sqrt((node1['lat'] - node2['lat'])**2 + (node1['lon'] - node2['lon'])**2)
            if dist < max_distance:
                weight = dist
                for jam in traffic_jams:
                    jam_dist = min(
                        math.sqrt((node1['lat'] - jam['lat'])**2 + (node1['lon'] - jam['lon'])**2),
                        math.sqrt((node2['lat'] - jam['lat'])**2 + (node2['lon'] - jam['lon'])**2)
                    )
                    if jam_dist < jam['radius'] / 111320:
                        weight *= (1 + jam['intensity'] * 0.7)
                graph['edges'][node1['id']].append((node2['id'], weight))
                graph['edges'][node2['id']].append((node1['id'], weight))

# Initialize graph
initialize_graph()

def dijkstra_shortest_path(start_id, end_id):
    if start_id not in graph['edges'] or end_id not in graph['edges']:
        return []

    distances = {node['id']: float('infinity') for node in graph['nodes']}
    distances[start_id] = 0
    previous = {node['id']: None for node in graph['nodes']}
    pq = [(0, start_id)]
    visited = set()

    while pq:
        current_distance, current_node = heappop(pq)

        if current_node in visited:
            continue

        visited.add(current_node)

        if current_node == end_id:
            break

        for neighbor, weight in graph['edges'][current_node]:
            if neighbor in visited:
                continue

            distance = current_distance + weight

            if distance < distances[neighbor]:
                distances[neighbor] = distance
                previous[neighbor] = current_node
                heappush(pq, (distance, neighbor))

    path = []
    current_node = end_id
    while current_node is not None:
        path.append(current_node)
        current_node = previous[current_node]
    path.reverse()

    if distances[end_id] == float('infinity'):
        return []

    result_path = []
    for node_id in path:
        node = next((n for n in graph['nodes'] if n['id'] == node_id), None)
        if node:
            result_path.append({'lat': node['lat'], 'lon': node['lon']})

    return result_path

def osrm_route(start_lat, start_lon, end_lat, end_lon, is_drone=False):
    if is_drone:
        path = []
        steps = 10
        for i in range(steps + 1):
            ratio = i / steps
            lat = start_lat + (end_lat - start_lat) * ratio
            lon = start_lon + (end_lon - start_lon) * ratio
            path.append({"lat": lat, "lon": lon})
        return path
    else:
        start_id = f"temp_start_{start_lat}_{start_lon}"
        end_id = f"temp_end_{end_lat}_{end_lon}"

        graph['nodes'].append({'id': start_id, 'lat': start_lat, 'lon': start_lon})
        graph['nodes'].append({'id': end_id, 'lat': end_lat, 'lon': end_lon})
        graph['edges'][start_id] = []
        graph['edges'][end_id] = []

        max_distance = 0.02
        for node in graph['nodes']:
            if node['id'] in [start_id, end_id]:
                continue
            dist_start = math.sqrt((start_lat - node['lat'])**2 + (start_lon - node['lon'])**2)
            dist_end = math.sqrt((end_lat - node['lat'])**2 + (end_lon - node['lon'])**2)
            if dist_start < max_distance:
                weight = dist_start
                for jam in traffic_jams:
                    jam_dist = math.sqrt((start_lat - jam['lat'])**2 + (start_lon - jam['lon'])**2)
                    if jam_dist < jam['radius'] / 111320:
                        weight *= (1 + jam['intensity'] * 0.7)
                graph['edges'][start_id].append((node['id'], weight))
                graph['edges'][node['id']].append((start_id, weight))
            if dist_end < max_distance:
                weight = dist_end
                for jam in traffic_jams:
                    jam_dist = math.sqrt((end_lat - jam['lat'])**2 + (end_lon - jam['lon'])**2)
                    if jam_dist < jam['radius'] / 111320:
                        weight *= (1 + jam['intensity'] * 0.7)
                graph['edges'][end_id].append((node['id'], weight))
                graph['edges'][node['id']].append((end_id, weight))

        path = dijkstra_shortest_path(start_id, end_id)

        graph['nodes'] = [n for n in graph['nodes'] if n['id'] not in [start_id, end_id]]
        graph['edges'].pop(start_id, None)
        graph['edges'].pop(end_id, None)
        for node_id in graph['edges']:
            graph['edges'][node_id] = [(nid, w) for nid, w in graph['edges'][node_id] if nid not in [start_id, end_id]]

        if not path:
            path = [
                {"lat": start_lat, "lon": start_lon},
                {"lat": end_lat, "lon": end_lon}
            ]

        return path

def generate_traffic_jams():
    global traffic_jams
    traffic_jams = []
    
    for zone in disaster_zones:
        if zone["risk_level"] == "high":
            for i in range(3):
                angle = random.uniform(0, 2 * math.pi)
                distance = random.uniform(0.003, 0.008)
                jam_lat = zone["lat"] + distance * math.cos(angle)
                jam_lon = zone["lon"] + distance * math.sin(angle)
                
                traffic_jams.append({
                    "id": len(traffic_jams) + 1,
                    "lat": jam_lat,
                    "lon": jam_lon,
                    "intensity": random.uniform(0.5, 1.0),
                    "radius": random.uniform(100, 300)
                })
    
    initialize_graph()

def send_disaster_alerts(disaster):
    if disaster["id"] in simulation_state["alerts_sent"]:
        return
    
    if disaster["risk_level"] == "high":
        simulation_state["alerts_sent"].add(disaster["id"])
        app.logger.info(f"Disaster {disaster['id']} marked as alerted")

def update_sensor_data():
    for zone in disaster_zones:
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
        
        if zone["risk_level"] == "high" and previous_risk_level != "high":
            send_disaster_alerts(zone)

def simulate_sensor_readings(zone_id):
    zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
    if not zone:
        return False

    if zone["type"] == "flood":
        zone["sensor_data"]["water_level"] = random.uniform(0, 10)
        zone["sensor_data"]["humidity"] = random.uniform(30, 100)
        if zone["sensor_data"]["water_level"] > 7:
            zone["risk_level"] = "high"
        elif zone["sensor_data"]["water_level"] > 4:
            zone["risk_level"] = "medium"
        else:
            zone["risk_level"] = "low"
    elif zone["type"] == "landslide":
        zone["sensor_data"]["soil_moisture"] = random.uniform(0, 100)
        zone["sensor_data"]["ground_movement"] = random.uniform(0, 10)
        if zone["sensor_data"]["soil_moisture"] > 80 or zone["sensor_data"]["ground_movement"] > 7:
            zone["risk_level"] = "high"
        elif zone["sensor_data"]["soil_moisture"] > 60 or zone["sensor_data"]["ground_movement"] > 4:
            zone["risk_level"] = "medium"
        else:
            zone["risk_level"] = "low"
    elif zone["type"] == "fire":
        zone["sensor_data"]["temperature"] = random.uniform(20, 50)
        zone["sensor_data"]["smoke_level"] = random.uniform(0, 100)
        if zone["sensor_data"]["temperature"] > 40 or zone["sensor_data"]["smoke_level"] > 70:
            zone["risk_level"] = "high"
        elif zone["sensor_data"]["temperature"] > 35 or zone["sensor_data"]["smoke_level"] > 40:
            zone["risk_level"] = "medium"
        else:
            zone["risk_level"] = "low"
    elif zone["type"] == "earthquake":
        zone["sensor_data"]["seismic_activity"] = random.uniform(0, 10)
        if zone["sensor_data"]["seismic_activity"] > 7:
            zone["risk_level"] = "high"
        elif zone["sensor_data"]["seismic_activity"] > 4:
            zone["risk_level"] = "medium"
        else:
            zone["risk_level"] = "low"

    zone["last_updated"] = datetime.now().isoformat()

    if zone["risk_level"] == "high" and zone_id not in simulation_state["warning_countdown"]:
        simulation_state["warning_countdown"][zone_id] = 30
        simulation_state["warning_zones"].add(zone_id)

    if zone_id in simulation_state["warning_countdown"]:
        simulation_state["warning_countdown"][zone_id] -= 1
        if simulation_state["warning_countdown"][zone_id] <= 0:
            return True
    return False

def trigger_disaster(zone_id):
    zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
    if zone:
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
        
        if zone not in simulation_state["active_disasters"]:
            simulation_state["active_disasters"].append(zone)
        
        if zone_id in simulation_state["warning_countdown"]:
            del simulation_state["warning_countdown"][zone_id]
        if zone_id in simulation_state["warning_zones"]:
            simulation_state["warning_zones"].remove(zone_id)

def handle_emergencies():
    high_risk_zones = [zone for zone in disaster_zones if zone["risk_level"] == "high"]
    
    landslide_zones = [zone for zone in high_risk_zones if zone["type"] == "landslide"]
    available_helicopters = [v for v in emergency_vehicles 
                           if v["type"] == "helicopter" and v["status"] == "standby"]
    
    for zone in landslide_zones:
        if available_helicopters:
            helicopter = available_helicopters.pop(0)
            assign_helicopter_to_zone(helicopter, zone)
    
    available_drones = [v for v in emergency_vehicles if v["type"] == "drone" and v["status"] == "standby"]
    
    for i, zone in enumerate(high_risk_zones):
        if not available_drones:
            break
        drone = available_drones.pop(0)
        assign_vehicle_to_zone(drone, zone, is_drone=True)

    while available_drones and high_risk_zones:
        for zone in high_risk_zones:
            if not available_drones:
                break
            drone = available_drones.pop(0)
            assign_vehicle_to_zone(drone, zone, is_drone=True)

    for zone in high_risk_zones:
        available_ambulances = [v for v in emergency_vehicles 
                              if v["type"] == "ambulance" and v["status"] == "standby"]
        available_fire_trucks = [v for v in emergency_vehicles 
                               if v["type"] == "fire_truck" and v["status"] == "standby"]
        available_police = [v for v in emergency_vehicles 
                          if v["type"] == "police" and v["status"] == "standby"]
        available_rescue = [v for v in emergency_vehicles 
                          if v["type"] == "rescue" and v["status"] == "standby"]
        
        if zone["type"] == "fire" and available_fire_trucks:
            vehicle = available_fire_trucks[0]
            assign_vehicle_to_zone(vehicle, zone)
            
        elif zone["type"] in ["flood", "earthquake"]:
            if available_rescue and zone["affected_people"] > 0:
                vehicle = available_rescue[0]
                assign_vehicle_to_zone(vehicle, zone)
            
            if available_ambulances and zone["affected_people"] > 0:
                ambulances_needed = min(len(available_ambulances), 
                                      (zone["affected_people"] // 4) + 1)
                for i in range(ambulances_needed):
                    ambulance = available_ambulances[i]
                    assign_vehicle_to_zone(ambulance, zone)
            
        if available_police:
            police = available_police[0]
            assign_vehicle_to_zone(police, zone)

def assign_vehicle_to_zone(vehicle, zone, is_drone=False):
    vehicle["status"] = "responding"
    vehicle["assigned_zone"] = zone

    offset_lat = random.uniform(-0.002, 0.002) if is_drone else 0
    offset_lon = random.uniform(-0.002, 0.002) if is_drone else 0
    vehicle_destination = {
        "lat": zone["lat"] + offset_lat,
        "lon": zone["lon"] + offset_lon
    }

    vehicle["destination"] = vehicle_destination
    vehicle["route"] = osrm_route(vehicle["lat"], vehicle["lon"], vehicle_destination["lat"], vehicle_destination["lon"], is_drone=is_drone)
    vehicle["route_index"] = 0

def assign_helicopter_to_zone(helicopter, zone):
    helicopter["status"] = "responding"
    helicopter["assigned_zone"] = zone
    
    helicopter["route"] = [
        {"lat": helicopter["lat"], "lon": helicopter["lon"]},
        {"lat": zone["lat"], "lon": zone["lon"]}
    ]
    helicopter["route_index"] = 0
    
    hospital_3 = next((h for h in hospitals if h["id"] == 3), None)
    if hospital_3:
        helicopter["destination"] = hospital_3

def find_nearest_hospital(lat, lon, required_specialties=None, exclude_hospitals=None):
    if exclude_hospitals is None:
        exclude_hospitals = []
    
    sorted_hospitals = sorted(
        [h for h in hospitals if h["id"] not in exclude_hospitals],
        key=lambda h: math.sqrt((lat - h['lat'])**2 + (lon - h['lon'])**2)
    )
    
    for hospital in sorted_hospitals:
        specialty_match = True
        if required_specialties:
            specialty_match = any(spec in hospital['specialties'] for spec in required_specialties)
            
        if hospital['available_beds'] > 0 and specialty_match:
            return hospital
    
    for hospital in sorted_hospitals:
        if hospital['available_beds'] > 0:
            return hospital
    
    return sorted_hospitals[0] if sorted_hospitals else None

def move_vehicles():
    current_time = datetime.now().timestamp()
    
    for vehicle in emergency_vehicles:
        if not vehicle["route"] or vehicle["route_index"] >= len(vehicle["route"]):
            continue
            
        current_point = {"lat": vehicle["lat"], "lon": vehicle["lon"]}
        target_point = vehicle["route"][vehicle["route_index"]]
        
        dx = target_point["lat"] - current_point["lat"]
        dy = target_point["lon"] - current_point["lon"]
        distance = math.sqrt(dx**2 + dy**2)
        
        if distance > 0:
            speed = vehicle["speed"]
            if vehicle["type"] != "helicopter":
                for jam in traffic_jams:
                    jam_distance = math.sqrt(
                        (current_point["lat"] - jam["lat"])**2 + 
                        (current_point["lon"] - jam["lon"])**2
                    )
                    if jam_distance < jam["radius"] / 111320:
                        speed *= (1 - jam["intensity"] * 0.7)
            
            step = min(speed, distance)
            vehicle["lat"] += (dx / distance) * step
            vehicle["lon"] += (dy / distance) * step
            
            if "rotation" not in vehicle:
                vehicle["rotation"] = math.atan2(dy, dx) * 180 / math.pi
            else:
                target_rotation = math.atan2(dy, dx) * 180 / math.pi
                current_rotation = vehicle["rotation"]
                angle_diff = ((target_rotation - current_rotation + 180) % 360) - 180
                rotation_speed = 5
                if abs(angle_diff) > rotation_speed:
                    if angle_diff > 0:
                        vehicle["rotation"] += rotation_speed
                    else:
                        vehicle["rotation"] -= rotation_speed
                else:
                    vehicle["rotation"] = target_rotation
        
        if distance < vehicle["speed"]:
            vehicle["route_index"] += 1
            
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
    if helicopter["status"] == "responding":
        helicopter["status"] = "on_scene"
        zone = helicopter["assigned_zone"]
        
        if zone and zone["affected_people"] > 0:
            patients_to_load = min(helicopter["capacity"], zone["affected_people"])
            helicopter["current_patients"] = patients_to_load
            zone["affected_people"] -= patients_to_load
            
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
        hospital = helicopter["destination"]
        if hospital:
            hospital["available_beds"] -= helicopter["current_patients"]
            if hospital["available_beds"] < 0:
                hospital["available_beds"] = 0
            helicopter["current_patients"] = 0
        
        helicopter["status"] = "standby"
        helicopter["assigned_zone"] = None
        helicopter["destination"] = None
        helicopter["route"] = []
        helicopter["route_index"] = 0
        helicopter["lat"] = 30.349277
        helicopter["lon"] = 77.889264

def generate_evacuation_routes():
    global evacuation_routes
    evacuation_routes = []
    
    for zone in disaster_zones:
        if zone["risk_level"] in ["high", "medium"]:
            safe_lat = zone["lat"] + 0.02
            safe_lon = zone["lon"] + 0.02
            
            route1 = osrm_route(zone["lat"], zone["lon"], safe_lat, safe_lon)
            route2 = osrm_route(zone["lat"]-0.005, zone["lon"]-0.005, safe_lat, safe_lon)
            
            evacuation_routes.append({
                "zone_id": zone["id"],
                "routes": [route1, route2],
                "generated_at": datetime.now().isoformat()
            })

def update_traffic_lights():
    global traffic_lights
    traffic_lights = [
        {"id": 1, "lat": 30.310, "lon": 78.015, "status": "red", "timer": 0},
        {"id": 2, "lat": 30.320, "lon": 78.025, "status": "green", "timer": 0},
        {"id": 3, "lat": 30.330, "lon": 78.035, "status": "red", "timer": 0}
    ]
    
    for light in traffic_lights:
        light["timer"] += 1
        if light["timer"] >= 10:
            light["status"] = "green" if light["status"] == "red" else "red"
            light["timer"] = 0
    
    responding_vehicles = [v for v in emergency_vehicles if v["status"] in ["responding", "transporting"]]
    
    for vehicle in responding_vehicles:
        for light in traffic_lights:
            for point in vehicle["route"]:
                dist = math.sqrt((point["lat"] - light["lat"])**2 + (point["lon"] - light["lon"])**2)
                if dist < 0.005:
                    light["status"] = "green"
                    light["timer"] = 0

def update_hospital_beds_automatically():
    for hospital in hospitals:
        if random.random() < 0.3:
            is_admission = random.random() < 0.5
            if is_admission and hospital["available_beds"] > 0:
                change = random.randint(1, min(3, hospital["available_beds"]))
                hospital["available_beds"] = max(0, hospital["available_beds"] - change)
            elif not is_admission and hospital["available_beds"] < hospital["beds"]:
                change = random.randint(1, min(3, hospital["beds"] - hospital["available_beds"]))
                hospital["available_beds"] = min(hospital["beds"], hospital["available_beds"] + change)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/reset')
def reset_simulation():
    global simulation_state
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
        "alerts_sent": set(),
        "warning_countdown": {},
        "warning_zones": set(),
        "iot_data": {"current_readings": {}}
    }
    return jsonify({"status": "success"})

@app.route('/api/data')
def get_data():
    global simulation_state
    current_time = time()
    
    if not simulation_state["initialized"]:
        simulation_state["initialized"] = True
        simulation_state["last_step_time"] = current_time
    
    if current_time - simulation_state["last_step_time"] >= simulation_state["step_duration"]:
        simulation_state["current_step"] += 1
        simulation_state["last_step_time"] = current_time
        
        if simulation_state["current_step"] <= len(disaster_zones):
            if len(simulation_state["active_disasters"]) < len(disaster_zones):
                simulation_state["active_disasters"].append(
                    disaster_zones[len(simulation_state["active_disasters"])]
                )
        
        elif simulation_state["current_step"] == len(disaster_zones) + 1:
            simulation_state["vehicles_deployed"] = True
        elif simulation_state["current_step"] == len(disaster_zones) + 2:
            simulation_state["drones_deployed"] = True
        elif simulation_state["current_step"] == len(disaster_zones) + 3:
            simulation_state["emergency_vehicles_deployed"] = True
    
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
    
    if simulation_state["vehicles_deployed"]:
        if simulation_state["drones_deployed"]:
            response_data["emergency_vehicles"].extend(
                [v for v in emergency_vehicles if v["type"] == "drone"]
            )
        if simulation_state["emergency_vehicles_deployed"]:
            response_data["emergency_vehicles"].extend(
                [v for v in emergency_vehicles if v["type"] != "drone"]
            )
            
            update_sensor_data()
            generate_traffic_jams()
            handle_emergencies()
            move_vehicles()
            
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

        data = request.get_json()
        change = data.get('change', 0)
        
        new_total = max(0, hospital["beds"] + change)
        new_available = max(0, hospital["available_beds"] + change)
        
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
    for zone_id in list(simulation_state["warning_countdown"].keys()):
        if simulate_sensor_readings(zone_id):
            trigger_disaster(zone_id)
            
    return jsonify({
        "sensor_data": simulation_state["iot_data"]["current_readings"],
        "warning_zones": list(simulation_state["warning_zones"]),
        "active_disasters": [z["id"] for z in simulation_state["active_disasters"]]
    })

@app.route('/mobile/alert')
def mobile_alert():
    high_risk_disasters = [d for d in disaster_zones if d["risk_level"] == "high"]
    
    return render_template(
        'mobile_alert.html',
        disasters=high_risk_disasters,
        current_time=datetime.now().isoformat()
    )

@app.route('/mobile/route')
def mobile_route():
    user_lat = float(request.args.get('lat', 30.3))
    user_lon = float(request.args.get('lon', 78.0))
    disaster_id = request.args.get('disaster_id')
    disaster = None
    
    if disaster_id:
        disaster = next((d for d in disaster_zones if str(d["id"]) == disaster_id), None)
    
    safe_location = find_nearest_safe_location(user_lat, user_lon, disaster)
    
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

def find_nearest_safe_location(user_lat, user_lon, disaster=None):
    safe_locations = hospitals.copy()
    
    if disaster:
        disaster_radius = 0.02
        safe_locations = [
            loc for loc in safe_locations 
            if math.sqrt((loc["lat"] - disaster["lat"])**2 + (loc["lon"] - disaster["lon"])**2) > disaster_radius
        ]
    
    if not safe_locations:
        return None
    
    safe_locations.sort(key=lambda loc: math.sqrt((user_lat - loc["lat"])**2 + (user_lon - loc["lon"])**2))
    
    safe_location = safe_locations[0].copy()
    safe_location["type"] = "hospital"
    safe_location["capacity"] = safe_location["available_beds"]
    
    return safe_location

@app.route('/api/simulate_high_risk/<int:zone_id>')
def simulate_high_risk(zone_id):
    zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
    if zone:
        previous_risk_level = zone["risk_level"]
        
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
        
        if previous_risk_level != "high":
            send_disaster_alerts(zone)
            
        if zone not in simulation_state["active_disasters"]:
            simulation_state["active_disasters"].append(zone)
        
        return jsonify({
            "status": "success", 
            "message": f"Simulated high-risk {zone['type']} disaster at {zone['name']}",
            "zone": zone
        })
    
    return jsonify({"status": "error", "message": "Zone not found"}), 404

@app.route('/qr_code')
def generate_qr_code():
    base_url = request.host_url.rstrip('/')
    alert_url = f"{base_url}/mobile/alert"
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(alert_url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer)
    buffer.seek(0)
    
    img_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return render_template(
        'qr_code.html',
        qr_code=img_str,
        alert_url=alert_url,
        phone_number=DEFAULT_PHONE
    )

@app.route('/update_phone', methods=['POST'])
def update_phone():
    global DEFAULT_PHONE
    phone = request.form.get('phone')
    if phone:
        DEFAULT_PHONE = phone
        return jsonify({"status": "success", "message": f"Phone number updated to {phone}"})
    
    return jsonify({"status": "error", "message": "No phone number provided"})

if __name__ == '__main__':
    app.run(debug=True)
# from flask import Flask, jsonify, render_template, request
# import random
# import math
# import requests
# from datetime import datetime
# from time import time
# import os
# import qrcode
# import io
# import base64
# import openrouteservice

# app = Flask(__name__)
# app.secret_key = os.urandom(24)  # For flash messages and session

# # Initialize OpenRouteService client (replace with your API key)
# ORS_API_KEY = "5b3ce3597851110001cf6248b7761de00c5e40939c82a82da8befe11"  # Get this from https://openrouteservice.org/
# ors_client = openrouteservice.Client(key=ORS_API_KEY)

# # Default phone number for alerts
# DEFAULT_PHONE = "+918755354252"

# # User phone numbers for mobile alerts
# EMERGENCY_CONTACTS = [
#     "+918755354252",
#     "+918755354252",
#     "+918755354252",
#     "+918755354252",
# ]

# # Simulation state
# simulation_state = {
#     "current_step": 0,
#     "last_step_time": time(),
#     "step_duration": 3,
#     "initialized": False,
#     "active_disasters": [],
#     "vehicles_deployed": False,
#     "drones_deployed": False,
#     "emergency_vehicles_deployed": False,
#     "paths_shown": False,
#     "alerts_sent": set(),
#     "warning_countdown": {},
#     "warning_zones": set(),
#     "iot_data": {"current_readings": {}}
# }

# # Data structures
# disaster_zones = [
#     {
#         "id": 1,
#         "name": "Flood-Prone Area",
#         "lat": 30.29438,
#         "lon": 78.05350,
#         "type": "flood",
#         "sensor_data": {"water_level": 0, "humidity": 0},
#         "risk_level": "low",
#         "last_updated": datetime.now().isoformat(),
#         "affected_people": 0,
#         "fatalities": 0
#     },
#     {
#         "id": 2,
#         "name": "Forest Fire Zone",
#         "lat": 30.2217473,
#         "lon": 78.1190583,
#         "type": "fire",
#         "sensor_data": {"temperature": 0, "smoke_level": 0},
#         "risk_level": "low",
#         "last_updated": datetime.now().isoformat(),
#         "affected_people": 0,
#         "fatalities": 0
#     },
#     {
#         "id": 3,
#         "name": "Earthquake Prone Area",
#         "lat": 30.3446,
#         "lon": 77.9546,
#         "type": "earthquake",
#         "sensor_data": {"seismic_activity": 0},
#         "risk_level": "low",
#         "last_updated": datetime.now().isoformat(),
#         "affected_people": 0,
#         "fatalities": 0
#     },
#     {
#         "id": 4,
#         "name": "Landslide Risk Zone",
#         "lat": 30.3846,
#         "lon": 78.1246,
#         "type": "landslide",
#         "sensor_data": {"soil_moisture": 0, "ground_movement": 0},
#         "risk_level": "low",
#         "last_updated": datetime.now().isoformat(),
#         "affected_people": 0,
#         "fatalities": 0
#     }
# ]

# hospitals = [
#     {
#         "id": 1,
#         "name": "City Emergency Hospital",
#         "lat": 30.320,
#         "lon": 78.030,
#         "beds": 50,
#         "available_beds": 50,
#         "specialties": ["trauma", "burns", "pediatrics"]
#     },
#     {
#         "id": 2,
#         "name": "Green Valley Medical Center",
#         "lat": 30.340,
#         "lon": 78.010,
#         "beds": 20,
#         "available_beds": 20,
#         "specialties": ["general", "surgery"]
#     },
#     {
#         "id": 3,
#         "name": "graphic era institute of medical sciences",
#         "lat": 30.349277,
#         "lon": 77.889264,
#         "beds": 35,
#         "available_beds": 35,
#         "specialties": ["cardiology", "neurology"]
#     }
# ]

# emergency_vehicles = [
#     {
#         "id": 1,
#         "type": "ambulance",
#         "lat": 30.290,
#         "lon": 78.000,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 4,
#         "current_patients": 0,
#         "speed": 0.0003
#     },
#     {
#         "id": 2,
#         "type": "fire_truck",
#         "lat": 30.31981,
#         "lon": 78.04121,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 0,
#         "current_patients": 0,
#         "speed": 0.0001
#     },
#     {
#         "id": 3,
#         "type": "police",
#         "lat": 30.26561,
#         "lon": 78.00097,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 0,
#         "current_patients": 0,
#         "speed": 0.00012
#     },
#     {
#         "id": 4,
#         "type": "rescue",
#         "lat": 30.325,
#         "lon": 78.015,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 6,
#         "current_patients": 0,
#         "speed": 0.0002
#     },
#     {
#         "id": 5,
#         "type": "drone",
#         "lat": 30.300,
#         "lon": 78.000,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "speed": 0.0005
#     },
#     {
#         "id": 6,
#         "type": "drone",
#         "lat": 30.310,
#         "lon": 78.040,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "speed": 0.0005
#     },
#     {
#         "id": 7,
#         "type": "drone",
#         "lat": 30.320,
#         "lon": 78.020,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "speed": 0.0005
#     },
#     {
#         "id": 8,
#         "type": "ambulance",
#         "lat": 30.349277,
#         "lon": 77.889264,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 4,
#         "current_patients": 0,
#         "speed": 0.0003
#     },
#     {
#         "id": 9,
#         "type": "rescue",
#         "lat": 30.290,
#         "lon": 78.050,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 6,
#         "current_patients": 0,
#         "speed": 0.0002
#     },
#     {
#         "id": 10,
#         "type": "police",
#         "lat": 30.26631,
#         "lon": 78.10625,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 0,
#         "current_patients": 0,
#         "speed": 0.00012
#     },
#     {
#         "id": 11,
#         "type": "helicopter",
#         "lat": 30.349277,
#         "lon": 77.889264,
#         "status": "standby",
#         "assigned_zone": None,
#         "destination": None,
#         "route": [],
#         "route_index": 0,
#         "capacity": 8,
#         "current_patients": 0,
#         "speed": 0.0007,
#         "base_helipad": 3
#     }
# ]

# helipads = [
#     {
#         "id": 3,
#         "name": "Hospital 3 Helipad",
#         "lat": 30.349277,
#         "lon": 77.889264,
#         "status": "operational",
#         "helicopters_available": 1
#     }
# ]

# evacuation_routes = []
# traffic_lights = []
# traffic_jams = []
# def dispatch_ambulance(disaster_lat, disaster_lon, hospital_lat, hospital_lon):
#     route_to_hospital = osrm_route(disaster_lat, disaster_lon, hospital_lat, hospital_lon, is_drone=False)
#     # ...ab is route ko frontend bhejo ya map pe plot karo...
#     return route_to_hospital

# def calculate_road_route(start_lat, start_lon, end_lat, end_lon, is_drone=False):
#     def osrm_route(start_lat, start_lon, end_lat, end_lon, is_drone=False):
#      if is_drone:
#         # Straight line for drones/helicopters
#         steps = 10
#         path = []
#         for i in range(steps + 1):
#             ratio = i / steps
#             lat = start_lat + (end_lat - start_lat) * ratio
#             lon = start_lon + (end_lon - start_lon) * ratio
#             path.append({"lat": lat, "lon": lon})
#         return path
#      else:
#         try:
#             coords = ((start_lon, start_lat), (end_lon, end_lat))
#             route = ors_client.directions(
#                 coords,
#                 profile="driving-car",  # ambulance/firetruck ke liye
#                 format="geojson"
#             )
#             points = route["features"][0]["geometry"]["coordinates"]
#             return [{"lat": lat, "lon": lon} for lon, lat in points]
#         except Exception as e:
#             print(f"Error fetching route from ORS: {e}")
#             # Fallback: straight line
#             return [
#                 {"lat": start_lat, "lon": start_lon},
#                 {"lat": end_lat, "lon": end_lon}
#             ]
#     if is_drone:
#         # Straight-line path for drones and helicopters
#         path = []
#         steps = 10
#         for i in range(steps + 1):
#             ratio = i / steps
#             lat = start_lat + (end_lat - start_lat) * ratio
#             lon = start_lon + (end_lon - start_lon) * ratio
#             path.append({"lat": lat, "lon": lon})
#         return path
#     else:
#         try:
#             # OpenRouteService expects coordinates in [lon, lat] format
#             coords = [[start_lon, start_lat], [end_lon, end_lat]]
#             route = ors_client.directions(
#                 coordinates=coords,
#                 profile="driving-car",  # Use car profile for ground vehicles
#                 format="geojson"
#             )
#             # Extract the route coordinates
#             route_coords = route["features"][0]["geometry"]["coordinates"]
#             # Convert to the format expected by the frontend: [{"lat": ..., "lon": ...}, ...]
#             path = [{"lat": coord[1], "lon": coord[0]} for coord in route_coords]
#             return path
#         except Exception as e:
#             print(f"Error calculating route: {e}")
#             # Fallback to straight-line path if routing fails
#             return [
#                 {"lat": start_lat, "lon": start_lon},
#                 {"lat": end_lat, "lon": end_lon}
#             ]

# def generate_traffic_jams():
#     global traffic_jams
#     traffic_jams = []
    
#     for zone in disaster_zones:
#         if zone["risk_level"] == "high":
#             for i in range(3):
#                 angle = random.uniform(0, 2 * math.pi)
#                 distance = random.uniform(0.003, 0.008)
#                 jam_lat = zone["lat"] + distance * math.cos(angle)
#                 jam_lon = zone["lon"] + distance * math.sin(angle)
                
#                 traffic_jams.append({
#                     "id": len(traffic_jams) + 1,
#                     "lat": jam_lat,
#                     "lon": jam_lon,
#                     "intensity": random.uniform(0.5, 1.0),
#                     "radius": random.uniform(100, 300)
#                 })

# def send_disaster_alerts(disaster):
#     if disaster["id"] in simulation_state["alerts_sent"]:
#         return
    
#     if disaster["risk_level"] == "high":
#         simulation_state["alerts_sent"].add(disaster["id"])
#         app.logger.info(f"Disaster {disaster['id']} marked as alerted")

# def update_sensor_data():
#     for zone in disaster_zones:
#         previous_risk_level = zone["risk_level"]
        
#         if zone["type"] == "flood":
#             zone["sensor_data"]["water_level"] = random.uniform(0, 10)
#             zone["sensor_data"]["humidity"] = random.uniform(30, 100)
#             if zone["sensor_data"]["water_level"] > 7:
#                 zone["risk_level"] = "high"
#                 zone["affected_people"] = random.randint(5, 20)
#                 zone["fatalities"] = random.randint(50, 200)
#             elif zone["sensor_data"]["water_level"] > 4:
#                 zone["risk_level"] = "medium"
#                 zone["affected_people"] = random.randint(1, 5)
#                 zone["fatalities"] = random.randint(5, 50)
#             else:
#                 zone["risk_level"] = "low"
#                 zone["affected_people"] = 0
#                 zone["fatalities"] = 0
#         elif zone["type"] == "landslide":
#             zone["sensor_data"]["soil_moisture"] = random.uniform(0, 100)
#             zone["sensor_data"]["ground_movement"] = random.uniform(0, 10)
#             if zone["sensor_data"]["soil_moisture"] > 80 or zone["sensor_data"]["ground_movement"] > 7:
#                 zone["risk_level"] = "high"
#                 zone["affected_people"] = random.randint(10, 25)
#                 zone["fatalities"] = random.randint(200, 500)
#             elif zone["sensor_data"]["soil_moisture"] > 60 or zone["sensor_data"]["ground_movement"] > 4:
#                 zone["risk_level"] = "medium"
#                 zone["affected_people"] = random.randint(3, 10)
#                 zone["fatalities"] = random.randint(50, 200)
#             else:
#                 zone["risk_level"] = "low"
#                 zone["affected_people"] = 0
#                 zone["fatalities"] = 0
#         elif zone["type"] == "fire":
#             zone["sensor_data"]["temperature"] = random.uniform(20, 50)
#             zone["sensor_data"]["smoke_level"] = random.uniform(0, 100)
#             if zone["sensor_data"]["temperature"] > 40 or zone["sensor_data"]["smoke_level"] > 70:
#                 zone["risk_level"] = "high"
#                 zone["affected_people"] = random.randint(5, 15)
#                 zone["fatalities"] = random.randint(50, 200)
#             elif zone["sensor_data"]["temperature"] > 35 or zone["sensor_data"]["smoke_level"] > 40:
#                 zone["risk_level"] = "medium"
#                 zone["affected_people"] = random.randint(1, 5)
#                 zone["fatalities"] = random.randint(5, 50)
#             else:
#                 zone["risk_level"] = "low"
#                 zone["affected_people"] = 0
#                 zone["fatalities"] = 0
#         elif zone["type"] == "earthquake":
#             zone["sensor_data"]["seismic_activity"] = random.uniform(0, 10)
#             if zone["sensor_data"]["seismic_activity"] > 7:
#                 zone["risk_level"] = "high"
#                 zone["affected_people"] = random.randint(10, 30)
#                 zone["fatalities"] = random.randint(500, 1200)
#             elif zone["sensor_data"]["seismic_activity"] > 4:
#                 zone["risk_level"] = "medium"
#                 zone["affected_people"] = random.randint(3, 10)
#                 zone["fatalities"] = random.randint(200, 500)
#             else:
#                 zone["risk_level"] = "low"
#                 zone["affected_people"] = 0
#                 zone["fatalities"] = 0
        
#         zone["last_updated"] = datetime.now().isoformat()
        
#         if zone["risk_level"] == "high" and previous_risk_level != "high":
#             send_disaster_alerts(zone)

# def simulate_sensor_readings(zone_id):
#     zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
#     if not zone:
#         return False

#     if zone["type"] == "flood":
#         zone["sensor_data"]["water_level"] = random.uniform(0, 10)
#         zone["sensor_data"]["humidity"] = random.uniform(30, 100)
#         if zone["sensor_data"]["water_level"] > 7:
#             zone["risk_level"] = "high"
#         elif zone["sensor_data"]["water_level"] > 4:
#             zone["risk_level"] = "medium"
#         else:
#             zone["risk_level"] = "low"
#     elif zone["type"] == "landslide":
#         zone["sensor_data"]["soil_moisture"] = random.uniform(0, 100)
#         zone["sensor_data"]["ground_movement"] = random.uniform(0, 10)
#         if zone["sensor_data"]["soil_moisture"] > 80 or zone["sensor_data"]["ground_movement"] > 7:
#             zone["risk_level"] = "high"
#         elif zone["sensor_data"]["soil_moisture"] > 60 or zone["sensor_data"]["ground_movement"] > 4:
#             zone["risk_level"] = "medium"
#         else:
#             zone["risk_level"] = "low"
#     elif zone["type"] == "fire":
#         zone["sensor_data"]["temperature"] = random.uniform(20, 50)
#         zone["sensor_data"]["smoke_level"] = random.uniform(0, 100)
#         if zone["sensor_data"]["temperature"] > 40 or zone["sensor_data"]["smoke_level"] > 70:
#             zone["risk_level"] = "high"
#         elif zone["sensor_data"]["temperature"] > 35 or zone["sensor_data"]["smoke_level"] > 40:
#             zone["risk_level"] = "medium"
#         else:
#             zone["risk_level"] = "low"
#     elif zone["type"] == "earthquake":
#         zone["sensor_data"]["seismic_activity"] = random.uniform(0, 10)
#         if zone["sensor_data"]["seismic_activity"] > 7:
#             zone["risk_level"] = "high"
#         elif zone["sensor_data"]["seismic_activity"] > 4:
#             zone["risk_level"] = "medium"
#         else:
#             zone["risk_level"] = "low"

#     zone["last_updated"] = datetime.now().isoformat()

#     if zone["risk_level"] == "high" and zone_id not in simulation_state["warning_countdown"]:
#         simulation_state["warning_countdown"][zone_id] = 30
#         simulation_state["warning_zones"].add(zone_id)

#     if zone_id in simulation_state["warning_countdown"]:
#         simulation_state["warning_countdown"][zone_id] -= 1
#         if simulation_state["warning_countdown"][zone_id] <= 0:
#             return True
#     return False

# def trigger_disaster(zone_id):
#     zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
#     if zone:
#         if zone["type"] == "landslide":
#             zone["sensor_data"]["soil_moisture"] = 90
#             zone["sensor_data"]["ground_movement"] = 8.5
#             zone["affected_people"] = random.randint(10, 25)
#             zone["fatalities"] = random.randint(200, 500)
#         elif zone["type"] == "flood":
#             zone["sensor_data"]["water_level"] = 8.5
#             zone["sensor_data"]["humidity"] = 95
#             zone["affected_people"] = random.randint(5, 20)
#             zone["fatalities"] = random.randint(50, 200)
#         elif zone["type"] == "fire":
#             zone["sensor_data"]["temperature"] = 45
#             zone["sensor_data"]["smoke_level"] = 80
#             zone["affected_people"] = random.randint(5, 15)
#             zone["fatalities"] = random.randint(50, 200)
#         elif zone["type"] == "earthquake":
#             zone["sensor_data"]["seismic_activity"] = 8.5
#             zone["affected_people"] = random.randint(10, 30)
#             zone["fatalities"] = random.randint(500, 1200)
            
#         zone["risk_level"] = "high"
#         zone["last_updated"] = datetime.now().isoformat()
        
#         if zone not in simulation_state["active_disasters"]:
#             simulation_state["active_disasters"].append(zone)
        
#         if zone_id in simulation_state["warning_countdown"]:
#             del simulation_state["warning_countdown"][zone_id]
#         if zone_id in simulation_state["warning_zones"]:
#             simulation_state["warning_zones"].remove(zone_id)

# def handle_emergencies():
#     high_risk_zones = [zone for zone in disaster_zones if zone["risk_level"] == "high"]
    
#     landslide_zones = [zone for zone in high_risk_zones if zone["type"] == "landslide"]
#     available_helicopters = [v for v in emergency_vehicles 
#                            if v["type"] == "helicopter" and v["status"] == "standby"]
    
#     for zone in landslide_zones:
#         if available_helicopters:
#             helicopter = available_helicopters.pop(0)
#             assign_helicopter_to_zone(helicopter, zone)
    
#     available_drones = [v for v in emergency_vehicles if v["type"] == "drone" and v["status"] == "standby"]
    
#     for i, zone in enumerate(high_risk_zones):
#         if not available_drones:
#             break
#         drone = available_drones.pop(0)
#         assign_vehicle_to_zone(drone, zone, is_drone=True)

#     while available_drones and high_risk_zones:
#         for zone in high_risk_zones:
#             if not available_drones:
#                 break
#             drone = available_drones.pop(0)
#             assign_vehicle_to_zone(drone, zone, is_drone=True)

#     for zone in high_risk_zones:
#         available_ambulances = [v for v in emergency_vehicles 
#                               if v["type"] == "ambulance" and v["status"] == "standby"]
#         available_fire_trucks = [v for v in emergency_vehicles 
#                                if v["type"] == "fire_truck" and v["status"] == "standby"]
#         available_police = [v for v in emergency_vehicles 
#                           if v["type"] == "police" and v["status"] == "standby"]
#         available_rescue = [v for v in emergency_vehicles 
#                           if v["type"] == "rescue" and v["status"] == "standby"]
        
#         if zone["type"] == "fire" and available_fire_trucks:
#             vehicle = available_fire_trucks[0]
#             assign_vehicle_to_zone(vehicle, zone)
            
#         elif zone["type"] in ["flood", "earthquake"]:
#             if available_rescue and zone["affected_people"] > 0:
#                 vehicle = available_rescue[0]
#                 assign_vehicle_to_zone(vehicle, zone)
            
#             if available_ambulances and zone["affected_people"] > 0:
#                 ambulances_needed = min(len(available_ambulances), 
#                                       (zone["affected_people"] // 4) + 1)
#                 for i in range(ambulances_needed):
#                     ambulance = available_ambulances[i]
#                     assign_vehicle_to_zone(ambulance, zone)
            
#         if available_police:
#             police = available_police[0]
#             assign_vehicle_to_zone(police, zone)

# def assign_vehicle_to_zone(vehicle, zone, is_drone=False):
#     vehicle["status"] = "responding"
#     vehicle["assigned_zone"] = zone

#     offset_lat = random.uniform(-0.002, 0.002) if is_drone else 0
#     offset_lon = random.uniform(-0.002, 0.002) if is_drone else 0
#     vehicle_destination = {
#         "lat": zone["lat"] + offset_lat,
#         "lon": zone["lon"] + offset_lon
#     }

#     vehicle["destination"] = vehicle_destination
#     vehicle["route"] = calculate_road_route(
#         vehicle["lat"], vehicle["lon"],
#         vehicle_destination["lat"], vehicle_destination["lon"],
#         is_drone=is_drone
#     )
#     vehicle["route_index"] = 0

# def assign_helicopter_to_zone(helicopter, zone):
#     helicopter["status"] = "responding"
#     helicopter["assigned_zone"] = zone
    
#     helicopter["route"] = [
#         {"lat": helicopter["lat"], "lon": helicopter["lon"]},
#         {"lat": zone["lat"], "lon": zone["lon"]}
#     ]
#     helicopter["route_index"] = 0
    
#     hospital_3 = next((h for h in hospitals if h["id"] == 3), None)
#     if hospital_3:
#         helicopter["destination"] = hospital_3

# def find_nearest_hospital(lat, lon, required_specialties=None, exclude_hospitals=None):
#     if exclude_hospitals is None:
#         exclude_hospitals = []
    
#     sorted_hospitals = sorted(
#         [h for h in hospitals if h["id"] not in exclude_hospitals],
#         key=lambda h: math.sqrt((lat - h['lat'])**2 + (lon - h['lon'])**2)
#     )
    
#     for hospital in sorted_hospitals:
#         specialty_match = True
#         if required_specialties:
#             specialty_match = any(spec in hospital['specialties'] for spec in required_specialties)
            
#         if hospital['available_beds'] > 0 and specialty_match:
#             return hospital
    
#     for hospital in sorted_hospitals:
#         if hospital['available_beds'] > 0:
#             return hospital
    
#     return sorted_hospitals[0] if sorted_hospitals else None

# def move_vehicles():
#     current_time = datetime.now().timestamp()
    
#     for vehicle in emergency_vehicles:
#         if not vehicle["route"] or vehicle["route_index"] >= len(vehicle["route"]):
#             continue
            
#         current_point = {"lat": vehicle["lat"], "lon": vehicle["lon"]}
#         target_point = vehicle["route"][vehicle["route_index"]]
        
#         dx = target_point["lat"] - current_point["lat"]
#         dy = target_point["lon"] - current_point["lon"]
#         distance = math.sqrt(dx**2 + dy**2)
        
#         if distance > 0:
#             speed = vehicle["speed"]
#             if vehicle["type"] != "helicopter":
#                 for jam in traffic_jams:
#                     jam_distance = math.sqrt(
#                         (current_point["lat"] - jam["lat"])**2 + 
#                         (current_point["lon"] - jam["lon"])**2
#                     )
#                     if jam_distance < jam["radius"] / 111320:
#                         speed *= (1 - jam["intensity"] * 0.7)
            
#             step = min(speed, distance)
#             vehicle["lat"] += (dx / distance) * step
#             vehicle["lon"] += (dy / distance) * step
            
#             if "rotation" not in vehicle:
#                 vehicle["rotation"] = math.atan2(dy, dx) * 180 / math.pi
#             else:
#                 target_rotation = math.atan2(dy, dx) * 180 / math.pi
#                 current_rotation = vehicle["rotation"]
#                 angle_diff = ((target_rotation - current_rotation + 180) % 360) - 180
#                 rotation_speed = 5
#                 if abs(angle_diff) > rotation_speed:
#                     if angle_diff > 0:
#                         vehicle["rotation"] += rotation_speed
#                     else:
#                         vehicle["rotation"] -= rotation_speed
#                 else:
#                     vehicle["rotation"] = target_rotation
        
#         if distance < vehicle["speed"]:
#             vehicle["route_index"] += 1
            
#             if vehicle["route_index"] >= len(vehicle["route"]):
#                 if vehicle["type"] == "helicopter":
#                     handle_helicopter_arrival(vehicle)
#                 else:
#                     handle_ground_vehicle_arrival(vehicle)

# def handle_ground_vehicle_arrival(vehicle):
#     if vehicle["status"] == "responding":
#         vehicle["status"] = "on_scene"
        
#         if vehicle["type"] in ["ambulance", "rescue"] and vehicle["assigned_zone"]:
#             zone = vehicle["assigned_zone"]
#             if zone["affected_people"] > 0:
#                 patients_to_load = min(vehicle["capacity"], zone["affected_people"])
#                 vehicle["current_patients"] = patients_to_load
#                 zone["affected_people"] -= patients_to_load
                
#                 tried_hospitals = []
#                 hospital = None
                
#                 while len(tried_hospitals) < len(hospitals):
#                     hospital = find_nearest_hospital(
#                         vehicle["lat"], vehicle["lon"],
#                         ["trauma"] if zone["type"] in ["earthquake", "fire"] else None,
#                         exclude_hospitals=tried_hospitals
#                     )
                    
#                     if hospital and hospital["available_beds"] >= vehicle["current_patients"]:
#                         break
                    
#                     if hospital:
#                         tried_hospitals.append(hospital["id"])
#                     hospital = None
                
#                 if hospital:
#                     vehicle["destination"] = hospital
#                     vehicle["route"] = calculate_road_route(
#                         vehicle["lat"], vehicle["lon"],
#                         hospital["lat"], hospital["lon"]
#                     )
#                     vehicle["route_index"] = 0
#                     vehicle["status"] = "transporting"
#                 else:
#                     hospital = find_nearest_hospital(vehicle["lat"], vehicle["lon"])
#                     vehicle["destination"] = hospital
#                     vehicle["route"] = calculate_road_route(
#                         vehicle["lat"], vehicle["lon"],
#                         hospital["lat"], hospital["lon"]
#                     )
#                     vehicle["route_index"] = 0
#                     vehicle["status"] = "transporting"
    
#     elif vehicle["status"] == "transporting":
#         hospital = vehicle["destination"]
#         if hospital:
#             if hospital["available_beds"] > 0:
#                 hospital["available_beds"] -= vehicle["current_patients"]
#                 if hospital["available_beds"] < 0:
#                     hospital["available_beds"] = 0
#             vehicle["current_patients"] = 0
        
#         vehicle["status"] = "standby"
#         vehicle["assigned_zone"] = None
#         vehicle["destination"] = None
#         vehicle["route"] = []
#         vehicle["route_index"] = 0

# def handle_helicopter_arrival(helicopter):
#     if helicopter["status"] == "responding":
#         helicopter["status"] = "on_scene"
#         zone = helicopter["assigned_zone"]
        
#         if zone and zone["affected_people"] > 0:
#             patients_to_load = min(helicopter["capacity"], zone["affected_people"])
#             helicopter["current_patients"] = patients_to_load
#             zone["affected_people"] -= patients_to_load
            
#             hospital_3 = next((h for h in hospitals if h["id"] == 3), None)
#             if hospital_3:
#                 helicopter["destination"] = hospital_3
#                 helicopter["route"] = [
#                     {"lat": helicopter["lat"], "lon": helicopter["lon"]},
#                     {"lat": hospital_3["lat"], "lon": hospital_3["lon"]}
#                 ]
#                 helicopter["route_index"] = 0
#                 helicopter["status"] = "transporting"
    
#     elif helicopter["status"] == "transporting":
#         hospital = helicopter["destination"]
#         if hospital:
#             hospital["available_beds"] -= helicopter["current_patients"]
#             if hospital["available_beds"] < 0:
#                 hospital["available_beds"] = 0
#             helicopter["current_patients"] = 0
        
#         helicopter["status"] = "standby"
#         helicopter["assigned_zone"] = None
#         helicopter["destination"] = None
#         helicopter["route"] = []
#         helicopter["route_index"] = 0
#         helicopter["lat"] = 30.349277
#         helicopter["lon"] = 77.889264

# def generate_evacuation_routes():
#     global evacuation_routes
#     evacuation_routes = []
    
#     for zone in disaster_zones:
#         if zone["risk_level"] in ["high", "medium"]:
#             safe_lat = zone["lat"] + 0.02
#             safe_lon = zone["lon"] + 0.02
            
#             route1 = calculate_road_route(zone["lat"], zone["lon"], safe_lat, safe_lon)
#             route2 = calculate_road_route(zone["lat"]-0.005, zone["lon"]-0.005, safe_lat, safe_lon)
            
#             evacuation_routes.append({
#                 "zone_id": zone["id"],
#                 "routes": [route1, route2],
#                 "generated_at": datetime.now().isoformat()
#             })

# def update_traffic_lights():
#     global traffic_lights
#     traffic_lights = [
#         {"id": 1, "lat": 30.310, "lon": 78.015, "status": "red", "timer": 0},
#         {"id": 2, "lat": 30.320, "lon": 78.025, "status": "green", "timer": 0},
#         {"id": 3, "lat": 30.330, "lon": 78.035, "status": "red", "timer": 0}
#     ]
    
#     for light in traffic_lights:
#         light["timer"] += 1
#         if light["timer"] >= 10:
#             light["status"] = "green" if light["status"] == "red" else "red"
#             light["timer"] = 0
    
#     responding_vehicles = [v for v in emergency_vehicles if v["status"] in ["responding", "transporting"]]
    
#     for vehicle in responding_vehicles:
#         for light in traffic_lights:
#             for point in vehicle["route"]:
#                 dist = math.sqrt((point["lat"] - light["lat"])**2 + (point["lon"] - light["lon"])**2)
#                 if dist < 0.005:
#                     light["status"] = "green"
#                     light["timer"] = 0

# def update_hospital_beds_automatically():
#     for hospital in hospitals:
#         if random.random() < 0.3:
#             is_admission = random.random() < 0.5
#             if is_admission and hospital["available_beds"] > 0:
#                 change = random.randint(1, min(3, hospital["available_beds"]))
#                 hospital["available_beds"] = max(0, hospital["available_beds"] - change)
#             elif not is_admission and hospital["available_beds"] < hospital["beds"]:
#                 change = random.randint(1, min(3, hospital["beds"] - hospital["available_beds"]))
#                 hospital["available_beds"] = min(hospital["beds"], hospital["available_beds"] + change)

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/api/reset')
# def reset_simulation():
#     global simulation_state
#     simulation_state = {
#         "current_step": 0,
#         "last_step_time": time(),
#         "step_duration": 3,
#         "initialized": False,
#         "active_disasters": [],
#         "vehicles_deployed": False,
#         "drones_deployed": False,
#         "emergency_vehicles_deployed": False,
#         "paths_shown": False,
#         "alerts_sent": set(),
#         "warning_countdown": {},
#         "warning_zones": set(),
#         "iot_data": {"current_readings": {}}
#     }
#     return jsonify({"status": "success"})

# @app.route('/api/data')
# def get_data():
#     global simulation_state
#     current_time = time()
    
#     if not simulation_state["initialized"]:
#         simulation_state["initialized"] = True
#         simulation_state["last_step_time"] = current_time
    
#     if current_time - simulation_state["last_step_time"] >= simulation_state["step_duration"]:
#         simulation_state["current_step"] += 1
#         simulation_state["last_step_time"] = current_time
        
#         if simulation_state["current_step"] <= len(disaster_zones):
#             if len(simulation_state["active_disasters"]) < len(disaster_zones):
#                 simulation_state["active_disasters"].append(
#                     disaster_zones[len(simulation_state["active_disasters"])]
#                 )
        
#         elif simulation_state["current_step"] == len(disaster_zones) + 1:
#             simulation_state["vehicles_deployed"] = True
#         elif simulation_state["current_step"] == len(disaster_zones) + 2:
#             simulation_state["drones_deployed"] = True
#         elif simulation_state["current_step"] == len(disaster_zones) + 3:
#             simulation_state["emergency_vehicles_deployed"] = True
    
#     response_data = {
#         "simulation_step": simulation_state["current_step"],
#         "hospitals": hospitals,
#         "disaster_zones": simulation_state["active_disasters"],
#         "emergency_vehicles": [],
#         "evacuation_routes": [],
#         "traffic_lights": [],
#         "traffic_jams": [],
#         "helipads": helipads,
#         "last_updated": datetime.now().isoformat(),
#         "show_alert": simulation_state["current_step"] == len(disaster_zones) + 1
#     }
    
#     if simulation_state["vehicles_deployed"]:
#         if simulation_state["drones_deployed"]:
#             response_data["emergency_vehicles"].extend(
#                 [v for v in emergency_vehicles if v["type"] == "drone"]
#             )
#         if simulation_state["emergency_vehicles_deployed"]:
#             response_data["emergency_vehicles"].extend(
#                 [v for v in emergency_vehicles if v["type"] != "drone"]
#             )
            
#             update_sensor_data()
#             generate_traffic_jams()
#             handle_emergencies()
#             move_vehicles()
            
#             response_data["evacuation_routes"] = evacuation_routes
#             response_data["traffic_lights"] = traffic_lights
#             response_data["traffic_jams"] = traffic_jams
    
#     return jsonify(response_data)

# @app.route('/api/simulate_disaster/<int:zone_id>')
# def simulate_disaster(zone_id):
#     zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
#     if zone:
#         if zone["type"] == "landslide":
#             zone["sensor_data"]["soil_moisture"] = 90
#             zone["sensor_data"]["ground_movement"] = 8.5
#             zone["affected_people"] = random.randint(10, 25)
#             zone["fatalities"] = random.randint(200, 500)
#         elif zone["type"] == "flood":
#             zone["sensor_data"]["water_level"] = 8.5
#             zone["sensor_data"]["humidity"] = 95
#             zone["affected_people"] = random.randint(5, 20)
#             zone["fatalities"] = random.randint(50, 200)
#         elif zone["type"] == "fire":
#             zone["sensor_data"]["temperature"] = 45
#             zone["sensor_data"]["smoke_level"] = 80
#             zone["affected_people"] = random.randint(5, 15)
#             zone["fatalities"] = random.randint(50, 200)
#         elif zone["type"] == "earthquake":
#             zone["sensor_data"]["seismic_activity"] = 8.5
#             zone["affected_people"] = random.randint(10, 30)
#             zone["fatalities"] = random.randint(500, 1200)
            
#         zone["risk_level"] = "high"
#         zone["last_updated"] = datetime.now().isoformat()
        
#         global simulation_state
#         simulation_state["vehicles_deployed"] = True
#         simulation_state["drones_deployed"] = True
#         simulation_state["emergency_vehicles_deployed"] = True
        
#         return jsonify({"status": "success", "zone": zone})
#     return jsonify({"status": "error", "message": "Zone not found"}), 404

# @app.route('/api/update_hospital_beds/<int:hospital_id>', methods=['POST'])
# def update_hospital_beds(hospital_id):
#     try:
#         hospital = next((h for h in hospitals if h["id"] == hospital_id), None)
#         if not hospital:
#             return jsonify({"status": "error", "message": "Hospital not found"}), 404

#         data = request.get_json()
#         change = data.get('change', 0)
        
#         new_total = max(0, hospital["beds"] + change)
#         new_available = max(0, hospital["available_beds"] + change)
        
#         hospital["beds"] = new_total
#         hospital["available_beds"] = new_available
        
#         return jsonify({
#             "status": "success",
#             "hospital": hospital,
#             "message": f"Updated bed count for {hospital['name']}"
#         })
#     except Exception as e:
#         return jsonify({"status": "error", "message": str(e)}), 500

# @app.route('/api/sensor_data')
# def get_sensor_data():
#     for zone_id in list(simulation_state["warning_countdown"].keys()):
#         if simulate_sensor_readings(zone_id):
#             trigger_disaster(zone_id)
            
#     return jsonify({
#         "sensor_data": simulation_state["iot_data"]["current_readings"],
#         "warning_zones": list(simulation_state["warning_zones"]),
#         "active_disasters": [z["id"] for z in simulation_state["active_disasters"]]
#     })

# @app.route('/mobile/alert')
# def mobile_alert():
#     high_risk_disasters = [d for d in disaster_zones if d["risk_level"] == "high"]
    
#     return render_template(
#         'mobile_alert.html',
#         disasters=high_risk_disasters,
#         current_time=datetime.now().isoformat()
#     )

# @app.route('/mobile/route')
# def mobile_route():
#     user_lat = float(request.args.get('lat', 30.3))
#     user_lon = float(request.args.get('lon', 78.0))
#     disaster_id = request.args.get('disaster_id')
#     disaster = None
    
#     if disaster_id:
#         disaster = next((d for d in disaster_zones if str(d["id"]) == disaster_id), None)
    
#     safe_location = find_nearest_safe_location(user_lat, user_lon, disaster)
    
#     route = None
#     if safe_location:
#         route = calculate_road_route(user_lat, user_lon, safe_location["lat"], safe_location["lon"])
    
#     return render_template(
#         'mobile_route.html',
#         user_lat=user_lat,
#         user_lon=user_lon,
#         disaster=disaster,
#         safe_location=safe_location,
#         route=route
#     )

# def find_nearest_safe_location(user_lat, user_lon, disaster=None):
#     safe_locations = hospitals.copy()
    
#     if disaster:
#         disaster_radius = 0.02
#         safe_locations = [
#             loc for loc in safe_locations 
#             if math.sqrt((loc["lat"] - disaster["lat"])**2 + (loc["lon"] - disaster["lon"])**2) > disaster_radius
#         ]
    
#     if not safe_locations:
#         return None
    
#     safe_locations.sort(key=lambda loc: math.sqrt((user_lat - loc["lat"])**2 + (user_lon - loc["lon"])**2))
    
#     safe_location = safe_locations[0].copy()
#     safe_location["type"] = "hospital"
#     safe_location["capacity"] = safe_location["available_beds"]
    
#     return safe_location

# @app.route('/api/simulate_high_risk/<int:zone_id>')
# def simulate_high_risk(zone_id):
#     zone = next((z for z in disaster_zones if z["id"] == zone_id), None)
#     if zone:
#         previous_risk_level = zone["risk_level"]
        
#         if zone["type"] == "landslide":
#             zone["sensor_data"]["soil_moisture"] = 90
#             zone["sensor_data"]["ground_movement"] = 8.5
#             zone["affected_people"] = random.randint(10, 25)
#             zone["fatalities"] = random.randint(200, 500)
#         elif zone["type"] == "flood":
#             zone["sensor_data"]["water_level"] = 8.5
#             zone["sensor_data"]["humidity"] = 95
#             zone["affected_people"] = random.randint(5, 20)
#             zone["fatalities"] = random.randint(50, 200)
#         elif zone["type"] == "fire":
#             zone["sensor_data"]["temperature"] = 45
#             zone["sensor_data"]["smoke_level"] = 80
#             zone["affected_people"] = random.randint(5, 15)
#             zone["fatalities"] = random.randint(50, 200)
#         elif zone["type"] == "earthquake":
#             zone["sensor_data"]["seismic_activity"] = 8.5
#             zone["affected_people"] = random.randint(10, 30)
#             zone["fatalities"] = random.randint(500, 1200)
            
#         zone["risk_level"] = "high"
#         zone["last_updated"] = datetime.now().isoformat()
        
#         if previous_risk_level != "high":
#             send_disaster_alerts(zone)
            
#         if zone not in simulation_state["active_disasters"]:
#             simulation_state["active_disasters"].append(zone)
        
#         return jsonify({
#             "status": "success",
#             "message": f"Simulated high-risk {zone['type']} disaster at {zone['name']}",
#             "zone": zone
#         })
    
#     return jsonify({"status": "error", "message": "Zone not found"}), 404

# @app.route('/qr_code')
# def generate_qr_code():
#     base_url = request.host_url.rstrip('/')
#     alert_url = f"{base_url}/mobile/alert"
    
#     qr = qrcode.QRCode(
#         version=1,
#         error_correction=qrcode.constants.ERROR_CORRECT_L,
#         box_size=10,
#         border=4,
#     )
#     qr.add_data(alert_url)
#     qr.make(fit=True)
    
#     img = qr.make_image(fill_color="black", back_color="white")
    
#     buffer = io.BytesIO()
#     img.save(buffer)
#     buffer.seek(0)
    
#     img_str = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
#     return render_template(
#         'qr_code.html',
#         qr_code=img_str,
#         alert_url=alert_url,
#         phone_number=DEFAULT_PHONE
#     )

# @app.route('/update_phone', methods=['POST'])
# def update_phone():
#     global DEFAULT_PHONE
#     phone = request.form.get('phone')
#     if phone:
#         DEFAULT_PHONE = phone
#         return jsonify({"status": "success", "message": f"Phone number updated to {phone}"})
    
#     return jsonify({"status": "error", "message": "No phone number provided"})

# if __name__ == '__main__':
#     app.run(debug=True)