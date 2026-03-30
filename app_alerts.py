from flask import Flask, jsonify
from flask_cors import CORS
import boto3
from decimal import Decimal
import os

app = Flask(__name__)
CORS(app)

# -------- AWS --------
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

sensor_table = dynamodb.Table('SensorData1')
state_table = dynamodb.Table('room_state')
alerts_table = dynamodb.Table('alerts')

# -------- DECIMAL FIX --------
def convert_decimal(obj):
    if isinstance(obj, list):
        return [convert_decimal(i) for i in obj]
    elif isinstance(obj, dict):
        return {k: convert_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, Decimal):
        return float(obj)
    return obj

# -------- IAQ CALCULATION --------
def calculate_iaq(pm25, voc, humidity, temperature):
    return (0.5 * pm25) + (0.3 * voc / 10) + (0.1 * humidity) + (0.1 * temperature)

# -------- CURRENT DATA --------
@app.route('/current-data', methods=['GET'])
def current_data():
    try:
        response = sensor_table.scan()
        items = response['Items']

        result = []

        for room in items:
            pm25 = float(room.get("pm25", 0))
            voc = float(room.get("voc", 0))
            humidity = float(room.get("humidity", 0))
            temperature = float(room.get("temperature", 0))

            current_iaq = calculate_iaq(pm25, voc, humidity, temperature)

            result.append({
                "room_id": room.get("unit_id"),
                "pm25": pm25,
                "voc": voc,
                "humidity": humidity,
                "temperature": temperature,
                "current_iaq": round(current_iaq, 2)
            })

        return jsonify(convert_decimal(result))

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -------- PREDICTED DATA --------
@app.route('/predicted-data', methods=['GET'])
def predicted_data():
    try:
        response = state_table.scan()
        items = response['Items']

        result = []

        for room in items:
            result.append({
                "room_id": room.get("room_id"),
                "predicted_iaq": float(room.get("predicted_iaq", 0)),
                "purifier_mode": room.get("purifier_mode"),
                "status": room.get("status"),
                "last_update": room.get("last_update")
            })

        return jsonify(convert_decimal(result))

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -------- ALERTS --------
@app.route('/alerts', methods=['GET'])
def get_alerts():
    try:
        response = alerts_table.scan()
        items = response['Items']

        # Sort latest first
        items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        return jsonify(convert_decimal(items))

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -------- ROOT --------
@app.route('/')
def home():
    return "VayuShield Alerts API Running 🚀"


# -------- RUN (IMPORTANT FOR RENDER) --------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port)