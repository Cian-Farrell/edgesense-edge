import serial
import csv
import time

SERIAL_PORT = '/dev/ttyACM0'
BAUD_RATE = 9600
CSV_PATH = 'data/baseline_data_room2.csv'

def main():
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print(f"Reading from Arduino on {SERIAL_PORT}")
    print(f"Logging to {CSV_PATH} — press Ctrl+C to stop")

    csv_file = open(CSV_PATH, 'a', newline='')
    csv_writer = csv.writer(csv_file)

    if csv_file.tell() == 0:
        csv_writer.writerow(['timeStamp', 'temp', 'humidity'])
        csv_file.flush()

    count = 0
    while True:
        if ser.in_waiting > 0:
            try:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                if not line or ',' not in line:
                    continue
                temp, humidity = line.split(',')
                # Confirm both values are actually valid numbers before logging
                temp = float(temp)
                humidity = float(humidity)
            except (UnicodeDecodeError, ValueError):
                # Corrupted or partial serial read — skip this line and
                # carry on rather than crashing the whole collection run
                continue

            timestamp = time.time()

            csv_writer.writerow([timestamp, temp, humidity])
            csv_file.flush()

            count += 1
            if count % 10 == 0:
                print(f"{count} readings logged... latest: temp={temp}, humidity={humidity}")

        time.sleep(0.1)

if __name__ == "__main__":
    main()
