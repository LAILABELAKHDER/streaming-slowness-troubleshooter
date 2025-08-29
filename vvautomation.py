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
import urllib.parse
import tempfile
import atexit
import shutil

# Vérification des arguments
if len(sys.argv) != 3:
    print("Usage: python vvautomation.py <scenario_id> <video_id>")
    sys.exit(1)

def setup_options():
    chrome_options = webdriver.ChromeOptions()

    # ✅ Créer un dossier temporaire pour éviter les conflits d'instances
    user_data_dir = tempfile.mkdtemp()
    chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
    atexit.register(lambda: shutil.rmtree(user_data_dir, ignore_errors=True))

    # ✅ Obligatoire avec sudo
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')

    # ✅ Pour garantir l'affichage
    chrome_options.add_argument('--start-maximized')
    chrome_options.add_argument('--disable-infobars')
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--disable-software-rasterizer')
    chrome_options.add_argument('--disable-search-engine-choice-screen')
    chrome_options.add_argument('--ignore-certificate-errors')
    chrome_options.add_argument('--disable-popup-blocking')
    chrome_options.add_argument('--disable-notifications')

    # ✅ Préférences de téléchargement automatique
    prefs = {
        "download.default_directory": "/home/laila-belakhdar/Downloads",
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    }
    chrome_options.add_experimental_option("prefs", prefs)

    return chrome_options

# Arguments
scenario_id = sys.argv[1]
video_id = sys.argv[2]
video_folder = f"video{video_id}"
base_url = "http://10.0.0.2/player.html"
video_url = f"{video_folder}/dash/stream.mpd"
final_url = f"{base_url}?video_url={video_url}&scenario_id={scenario_id}&video_id={video_id}"

print("➡️  URL générée :", final_url)

# Lancer Chrome
driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=setup_options()
)

# 🪟 Forcer la fenêtre à s'afficher visiblement
driver.set_window_position(0, 0)
driver.set_window_size(1280, 720)

# Optionnel : visite rapide de Google pour forcer le rendu graphique
driver.get("https://www.google.com")
sleep(2)

# Lecture de la vidéo
driver.get(final_url)

def rechercheinit():
    recherche = driver.find_element(By.ID, 'videoPlayer')
    recherche.click()
    try:
        WebDriverWait(driver, 10).until(
            lambda d: d.find_element(By.ID, "videoStartFailure").text.strip() == "No"
        )
        print("✅ Video started successfully.")
    except Exception as e:
        failure_text = driver.find_element(By.ID, "videoStartFailure").text.strip()
        log_timeout_scenario(scenario_id, str(e))
        raise Exception(f"❌ Video start failure after 10s: status = {failure_text}")

def finlecture():
    print("⏳ Waiting for video to finish...")
    WebDriverWait(driver, 3000).until(
        lambda d: d.execute_script("return window.isFinalPlaybackEnded === true")
    )
    print("✅ Video playback completed.")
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

# Nettoyage du cache navigateur
sleep(3)
driver.execute_cdp_cmd('Network.clearBrowserCache', {})
driver.execute_cdp_cmd('Network.clearBrowserCookies', {})

# Fermeture
driver.quit()
print("🧹 Fermeture du navigateur.")
