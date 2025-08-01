import requests
import time
import logging
import os

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# URL to ping
REPLIT_URL = os.getenv('REPLIT_URL') or 'http://localhost:8080/'

def ping_loop(interval=30):
    logger.info(f"🔁 Starting ping loop to {REPLIT_URL} every {interval} seconds.")
    while True:
        try:
            response = requests.get(REPLIT_URL)
            logger.info(f"✅ Ping success: {response.status_code}")
        except Exception as e:
            logger.warning(f"⚠️ Ping failed: {e}")
        time.sleep(interval)

if __name__ == "__main__":
    ping_loop()