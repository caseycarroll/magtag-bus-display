import json
import os
import time
import alarm
import board
from adafruit_magtag.magtag import MagTag

TRIMET_APP_ID = os.getenv("TRIMET_APP_ID")
UTC_OFFSET_SECONDS = -8 * 3600

def format_arrival_time(arrival_ms):
    if not arrival_ms:
        return "--:--"
    timestamp_seconds = int(arrival_ms) // 1000
    arrival_time_struct = time.localtime(timestamp_seconds + UTC_OFFSET_SECONDS)
    hour_24 = arrival_time_struct.tm_hour
    minute = arrival_time_struct.tm_min

    suffix = "am" if hour_24 < 12 else "pm"
    hour_12 = (hour_24 % 12) or 12

    return "{}:{:02d}{}".format(hour_12, minute, suffix)

def fetch_arrival_times():
    formatted_arrivals = ["--:--", "--:--"]
    try:
        response = magtag.fetch(auto_refresh=False)
        data = json.loads(response) if isinstance(response, str) else response
        arrivals = data.get("resultSet", {}).get("arrival", []) if isinstance(data, dict) else []
        # Only render the last two arrivals, oldest to newest.
        last_two_arrivals = arrivals[-2:]
        for i, arrival in enumerate(last_two_arrivals):
            print(f"Processing arrival index: {len(arrivals) - len(last_two_arrivals) + i}")
            arrival_ms = arrival.get("estimated", arrival.get("scheduled", ""))
            arrival_time = format_arrival_time(arrival_ms)
            formatted_arrivals[i] = arrival_time

        print(f"Fetched arrival times: {', '.join(formatted_arrivals)}")
    except Exception as e:
        print(f"Error fetching data: {e}")
    
    return formatted_arrivals

locID = 423 # 34th and Belmont westbound
if isinstance(alarm.wake_alarm, alarm.pin.PinAlarm):
    if alarm.wake_alarm.pin == board.D11:
        locID = 12892 # 34th and Hawthorne westbound

trimet_arrival_url = f"https://developer.trimet.org/ws/v2/arrivals?locIDs={locID}&appID={TRIMET_APP_ID}"
magtag = MagTag(url = trimet_arrival_url)
arrivals = fetch_arrival_times()

bus_15_pos = 155
bus_14_pos = 230
caret_pos = (bus_15_pos + 10) if locID == 423 else (bus_14_pos + 10)
labels = [
    { "text": "Departs", "pos": (12, 12), "scale": 1.5 },
    { "text": arrivals[0], "pos": (12, 44), "scale": 4 },
    { "text": "Next Departure", "pos": (12, 96), "scale": 1 },
    { "text": arrivals[1], "pos": (12, magtag.graphics.display.height - 16), "scale": 1.5 },
    { "text": "15wb", "pos": (bus_15_pos, magtag.graphics.display.height - 4), "scale": 1.25 },
    { "text": "14wb", "pos": (bus_14_pos, magtag.graphics.display.height - 4), "scale": 1.25 },
    { "text": "v", "pos": (caret_pos, magtag.graphics.display.height - 16), "scale": 1.25}
]

for i, label in enumerate(labels):
    magtag.add_text(
        text_position=label["pos"],
        text_scale=label["scale"]
    )
    magtag.set_text(label["text"], i, auto_refresh=False)

magtag.graphics.display.refresh()

magtag.peripherals.deinit()
button_pins = (board.D15, board.D14, board.D12, board.D11)
pin_alarms = [
    alarm.pin.PinAlarm(pin=p, value=False, pull=True)
    for p in button_pins
]
alarm.exit_and_deep_sleep_until_alarms(*pin_alarms)
    
