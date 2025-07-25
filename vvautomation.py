#!/usr/bin/env python3
import sys
import time
import csv 
import os 
from time import sleep
from selenium.webdriver.support.ui import WebDriverWait
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
import urllib.parse

# Vérification des arguments
if len(sys.argv) != 3:
    print("Usage: python vvautomation.py <scenario_id> <video_id>")
    sys.exit(1)



# Configuration Chrome
def setup_options():
   timeout = 30  # temps max pour attendre les éléments
   chrome_options = webdriver.ChromeOptions()
   chrome_options.add_argument('--no-sandbox')
   chrome_options.add_argument('--disk-cache-size=0')
   chrome_options.add_argument('--disable-application-cache')
   chrome_options.add_argument('--aggressive-cache-discard')
   chrome_options.add_argument('--disable-gpu')
   chrome_options.add_argument('--disable-software-rasterizer')
   chrome_options.add_argument('--disable-dev-shm-usage')
   chrome_options.add_argument('--start-maximized')
   chrome_options.add_argument('--disable-infobars') 
   chrome_options.add_argument('--disable-extensions')
   chrome_options.add_argument('--remote-debugging-port=9222')
   chrome_options.add_argument('--disable-background-networking')
   chrome_options.add_argument('--disable-sync')
   chrome_options.add_argument('--metrics-recording-only')
   chrome_options.add_argument('--disable-default-apps')
   prefs = {
       "download.default_directory": "/home/laila-belakhdar/Downloads",
       "download.prompt_for_download": False,
       "download.directory_upgrade": True,
       "safebrowsing.enabled": True
   }
   chrome_options.add_experimental_option("prefs", prefs)

   return chrome_options 


# Arguments
scenario_id  = sys.argv[1]      # ex: SC55
video_id     = sys.argv[2]      # ex: VID99

video_folder = f"video{video_id}"  # ex: video2

# Construction de l'URL
base_url   = "http://10.0.0.2/player.html"
video_url  = f"{video_folder}/dash/stream.mpd"
final_url  = f"{base_url}?video_url={video_url}&scenario_id={scenario_id}&video_id={video_id}"

print("➡️  URL générée :", final_url)

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=setup_options()
)

driver.get("https://www.google.com")

sleep(3)


# Chargement du player
driver.get(final_url)

def rechercheinit(): 
     recherche=driver.find_element(By.ID, 'videoPlayer')
     recherche.click()
     try: 
         # On attend jusqu'à 10 secondes que la vidéo démarre
        WebDriverWait(driver, 10).until(
            lambda d: d.find_element(By.ID, "videoStartFailure").text.strip() == "No"
        )
        print(" Video started successfully.")
     except Exception as e : 
           failure_text = driver.find_element(By.ID, "videoStartFailure").text.strip()
           log_timeout_scenario(scenario_id, str(e))
           raise Exception(f" Video start failure detected after 10s: status = {failure_text}")


def finlecture():
     # Attendre qu’un indicateur DOM signale la fin 
     print("Waiting for video to finish...")
     WebDriverWait(driver,3000).until(
        lambda d: d.execute_script("return window.isFinalPlaybackEnded === true")
    )
     print(" Video playback completed")
     assert driver.execute_script("return window.isFinalPlaybackEnded === true")

def log_timeout_scenario(scenario_id, error_msg, csv_path="timeouts.csv"):
    file_exists = os.path.isfile(csv_path)

    with open(csv_path, mode="a", newline='') as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["scenario_id", "error"])
        writer.writerow([scenario_id, error_msg])

# Lancer les fonctions
rechercheinit()
finlecture()

# Fermer proprement
sleep(3)
# Clear browser cache
driver.execute_cdp_cmd('Network.clearBrowserCache', {})
# You can also clear cookies if needed
driver.execute_cdp_cmd('Network.clearBrowserCookies', {})
#Fermeture de navigateur 
driver.quit()
print("🧹 Fermeture du navigateur.")

