import serial
import time
import json
import joblib
import pandas as pd
from awscrt import io, mqtt
from awsiot import mqtt_connection_builder

# Serial config — Linux device path, not a Windows COM port
SERIAL_PORT = '/dev/ttyACM0'
BAUD_RATE = 9600

# AWS IoT config
ENDPOINT = "a3ukfj6l4dra4j-ats.iot.eu-west-1.amazonaws.com"
CLIENT_ID = "edgesense-raspberry-pi"
TOPIC = "edgesense/sensor-data"
CERT_PATH = "certs/86f52f8b5a613ca70021e08a299db7a2a110aeb70eef4239b4615a4ab88befd6-certificate.pem.crt"
KEY_PATH = "certs/86f52f8b5a613ca70021e08a299db7a2a110aeb70eef4239b4615a4ab88befd6-private.pem.key"
CA_PATH = "certs/AmazonRootCA1.pem"

# Trained model (ED-3)
MODEL_PATH = "models/isolation_forest_model.joblib"

def connect_mqtt():
    event_loop_group = io.EventLoopGroup(1)
    host_resolver = io.DefaultHostResolver(event_loop_group)
    client_bootstrap = io.ClientBootstrap(event_loop_group, host_resolver)

    mqtt_connection = mqtt_connection_builder.mtls_from_path(
        endpoint=ENDPOINT,
        cert_filepath=CERT_PATH,
        pri_key_filepath=KEY_PATH,
        client_bootstrap=client_bootstrap,
        ca_filepath=CA_PATH,
        client_id=CLIENT_ID,
        clean_session=False,
        keep_alive_secs=30
    )

    print("Connecting to AWS IoT Core...")
    connect_future = mqtt_connection.connect()
    connect_future.result()
    print("Connected!")
    return mqtt_connection

def read_serial(mqtt_connection, model):
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"Reading from Arduino on {SERIAL_PORT}")

    while True:
        if ser.in_waiting > 0:
            line = ser.readline().decode('utf-8').strip()
            temp, humidity = line.split(',')
            temp = float(temp)
            humidity = float(humidity)
            timestamp = time.time()

            # Score this reading locally with the trained Isolation Forest.
            # predict() returns 1 for normal, -1 for anomaly — we convert
            # that to a plain boolean to match the existing SensorReading
            # entity field (anomaly: true/false) on the cloud side.
            reading_df = pd.DataFrame([[temp, humidity]], columns=['temp', 'humidity'])
            prediction = model.predict(reading_df)[0]
            is_anomaly = bool(prediction == -1)

            payload = json.dumps({
                "temp": temp,
                "humidity": humidity,
                "timeStamp": timestamp,
                "anomaly": is_anomaly
            })

            mqtt_connection.publish(
                topic=TOPIC,
                payload=payload,
                qos=mqtt.QoS.AT_LEAST_ONCE
            )
            print(f"Published: {payload}")

        time.sleep(0.1)

if __name__ == "__main__":
    print("Loading trained Isolation Forest model...")
    model = joblib.load(MODEL_PATH)
    print("Model loaded.")

    mqtt_connection = connect_mqtt()
    read_serial(mqtt_connection, model)
