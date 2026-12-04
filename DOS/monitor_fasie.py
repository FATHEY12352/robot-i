"""
FASIE Monitor & Continuous Loop Alarm System
Periodically monitors https://online.fasie.ru/
When server is responsive (HTTP 200), triggers loud alarm bursts and keeps monitoring so if user is still asleep or takes a few minutes, it keeps alerting or will re-alert.
"""

import sys
import time
import ssl
import urllib.request
import urllib.error
import winsound
from datetime import datetime

TARGET_URL = "https://online.fasie.ru/m/contest-query/pages/355746/category/6912"
POLL_INTERVAL_SECONDS = 30
CONSECUTIVE_SUCCESS_REQUIRED = 2

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
    'Cache-Control': 'no-cache'
}

def trigger_loud_alarm(duration_seconds=45):
    print("\n" + "="*60)
    print(">>> ALARM TRIGGERED: FASIE SERVER IS ONLINE! <<<")
    print("="*60 + "\n")
    sys.stdout.flush()

    end_time = time.time() + duration_seconds
    toggle = True
    while time.time() < end_time:
        try:
            freq = 1500 if toggle else 1000
            toggle = not toggle
            winsound.Beep(freq, 350)
            time.sleep(0.08)
        except Exception as e:
            time.sleep(0.5)

def check_endpoint(url):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=12) as response:
            return response.status, len(response.read()), None
    except urllib.error.HTTPError as e:
        return e.code, 0, str(e)
    except Exception as e:
        return 0, 0, str(e)

def main():
    print("="*60)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] FASIE Monitor Resumed (Persistent)")
    print(f"Target: {TARGET_URL}")
    print("="*60)
    sys.stdout.flush()

    success_streak = 0
    iteration = 0
    alarms_fired = 0

    while True:
        iteration += 1
        now_str = datetime.now().strftime("%H:%M:%S")

        status, length, err = check_endpoint(TARGET_URL)

        if status == 200:
            success_streak += 1
            print(f"[{now_str}] Check #{iteration}: SUCCESS (HTTP 200, {length} bytes) | Streak: {success_streak}/{CONSECUTIVE_SUCCESS_REQUIRED}")
        elif status == 429:
            success_streak = 0
            print(f"[{now_str}] Check #{iteration}: HTTP 429 (Heavy traffic/rate limit)")
        else:
            success_streak = 0
            print(f"[{now_str}] Check #{iteration}: Status {status} ({err})")

        sys.stdout.flush()

        if success_streak >= CONSECUTIVE_SUCCESS_REQUIRED:
            alarms_fired += 1
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Firing Alarm #{alarms_fired}!")
            trigger_loud_alarm(45)
            success_streak = 0  # reset streak so it alerts again if it stays up or comes up again
            time.sleep(10)

        time.sleep(POLL_INTERVAL_SECONDS)

if __name__ == "__main__":
    main()
