#!/usr/bin/env python3
"""
Mininet‑WiFi experiment runner avec nettoyage robuste.
Après l'exécution, toutes les interfaces, namespaces, démons wmediumd/hostapd,
processus iperf/nginx, règles iptables, etc. sont libérés afin de relancer le
script sans redémarrage.
"""

import sys
import csv
import subprocess
import time
import os
from mininet.log import setLogLevel, info
from mininet.node import Host, DefaultController
from mn_wifi.net import Mininet_wifi
from mn_wifi.node import Station, OVSKernelAP
from mn_wifi.link import wmediumd
from mn_wifi.wmediumdConnector import interference
from mn_wifi.cli import CLI
from pathlib import Path




def _run(cmd):
    """Exécute une commande shell silencieusement (0 si succès)."""
    return subprocess.call(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def clean_env():
    """Nettoyage profond de tout l'environnement Mininet‑WiFi."""

    print("[INFO] Nettoyage profond de l'environnement réseau…")

    # 1. Nettoyage Mininet de base
    _run("sudo mn -c")

    # 2. Arrêt des démons et processus éventuels
    for proc in ("iperf", "nginx", "wmediumd", "hostapd", "mnexec", "Tunnel=Ethernet"):
        _run(f"pkill -9 -f {proc}")

    # 3. Interfaces Wi‑Fi fantômes (mac80211_hwsim)
    _run("iw dev | awk '/Interface/ {print $2}' | xargs -r -n1 iw dev {} del")

    # 4. Vidage des règles iptables éventuelles (NAT, forwarding)
    _run("iptables -t nat -F")
    _run("iptables -F")

    # 5. Fichiers et sockets temporaires
    _run("rm -f /tmp/vconn* /tmp/vlogs* /tmp/*.out /tmp/*.log")
    _run("rm -f ~/.ssh/mn/*")
    _run("rm -rf /tmp/mininet* /var/run/mn*")

    print("*** Cleanup complete.")


def configure_interference(ap, interfering_node, medium_availability):
    udp_rates = {
        100: '0mbps',
        70: '10mbps',
        50: '20mbps',
        30: '30mbps',
        15: '40mbps'
    }
    udp_rate = udp_rates.get(medium_availability, '10mbps')
    interfering_node.cmd('pkill iperf')
    ap.cmd('pkill iperf')
    if medium_availability != 100:
        ap.cmd('iperf -s -u -p 5001 &')
        interfering_node.cmd(f'iperf -c {ap.IP()} -u -b {udp_rate}  -t 600 -p 5001 &')
    
def run_vvautomation_from_sta1(sta1, scenario_id, video_id):
    cmd = f"python3 /home/laila-belakhdar/wemon-video/vvautomation.py {scenario_id} {video_id}"
    print(f"[sta1] ▶ Lecture vidéo {video_id} pour scénario {scenario_id}")
    output = sta1.cmd(cmd)
    print(output)

def wait_for_new_combined_json(previous_files, experiment_id, video_id, timeout=6000):
    downloads = Path("/home/laila-belakhdar/Downloads")
    pattern = f"videoMetrics_scenario_{experiment_id}_{video_id}.json"
    start_time = time.time()

    while time.time() - start_time < timeout:
        new_file = downloads / pattern
        if new_file.exists() and new_file not in previous_files:
            time.sleep(2)
            return str(new_file)
        time.sleep(1)

    raise TimeoutError(f"❌ Le fichier {pattern} n’a pas été détecté après {timeout} secondes.")



def myNetwork(server_cpu_v=1, fading_v=3, delay_v='0ms', loss_v=0, bw_v=100,
              client_cpu_v=1, medium_availability_v=100, experiment_id=None):

    setLogLevel('info')
    net = Mininet_wifi(topo=None, build=False, link=wmediumd, wmediumd_mode=interference, ipBase='10.0.0.0/8')

    c0 = net.addController(name='c0', controller=DefaultController, protocol='tcp', port=6653)
    ap1 = net.addAccessPoint('ap1', cls=OVSKernelAP, ssid='ap1-ssid', channel='1', mode='g', position='477.0,241.0,0')

    server = net.addHost('server', cls=Host, ip='10.0.0.2', defaultRoute=None, cpu=server_cpu_v)
    sta1 = net.addStation('sta1', ip='10.0.0.1', position='480.0,241.0,0', cpu=client_cpu_v)
    sta2 = net.addStation('sta2', ip='10.0.0.3', position='470.0,241.0,0', cpu=1)

    net.setPropagationModel(model="logDistance", exp=fading_v)
    net.configureWifiNodes()


    net.addLink(server, ap1, loss=loss_v, delay=delay_v, bw=bw_v)

    net.build()
    for controller in net.controllers:
        controller.start()
        
    info("*** Configuring NAT\n")
    net.addNAT(name='nat0', linkTo='ap1', ip='10.0.0.254').configDefault()

    net.start()
    net.get('ap1').start([c0])
    sta1.cmd('iw dev sta1-wlan0 connect ap1-ssid')

    configure_interference(ap1, sta2, medium_availability_v)
    sta1.cmd('ip route add default via 10.0.0.254')
    sta1.cmd('echo "nameserver 8.8.8.8" > /etc/resolv.conf')


    server.cmd('nginx -c /home/laila-belakhdar/wemon-video/nginx.conf1')
    server.cmd('nginx -t')
    server.cmd('nginx -s reload')
    time.sleep(3)

    

    print('Starting the ping test to server from sta1')
    ping_result = sta1.cmd(f'ping -c 300 -i 0.1 {server.IP()}')
    print(ping_result)

    print(f"sta1 IP: {sta1.IP()}")
    print(f"server IP: {server.IP()}")
    print(server.cmd(f'ping -c 3 {sta1.IP()}'))

    test_port = 5002

    info('Measuring TCP Downlink (server to sta1)\n')
    sta1.cmd('pkill iperf')
    server.cmd('pkill iperf')
    sta1.cmd(f'iperf -s -p {test_port} &')
    time.sleep(3)
    downlink_result_tcp = server.cmd(f'iperf -c {sta1.IP()} -p {test_port} -t 10')
    print('TCP Downlink result:', downlink_result_tcp)
    sta1.cmd('pkill iperf')

    info('Measuring TCP Uplink (sta1 to server)\n')
    server.cmd(f'iperf -s -p {test_port} &')
    time.sleep(3)
    uplink_result_tcp = sta1.cmd(f'iperf -c {server.IP()} -p {test_port} -t 10')
    print('TCP Uplink result:', uplink_result_tcp)
    server.cmd('pkill iperf')


    OUTPUT_DIR = "/home/laila-belakhdar/wemon-video/results"
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filename = os.path.join(OUTPUT_DIR, f"QoS_Scenario_{experiment_id}.csv")

    with open(filename, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([experiment_id, uplink_result_tcp, downlink_result_tcp, ping_result])

    

    downloads = Path("/home/laila-belakhdar/Downloads")


    for video_id in ['1', '2', '3']:
      print(f"🎬 Lancement vidéo {video_id}")
      previous_files = set(downloads.glob(f"videoMetrics_scenario_{experiment_id}_{video_id}.json"))

      run_vvautomation_from_sta1(sta1, int(experiment_id), video_id)

      try:
        latest_json = wait_for_new_combined_json(previous_files, experiment_id, video_id)
        print(f"✅ Fichier JSON détecté : {latest_json}")
      except TimeoutError as e:
        print(f"❌ {e}")
        break

        
    open('/tmp/mininet_done.flag', 'a').close()

    try:
        time.sleep(2)
    finally:
        info("*** Arrêt du réseau\n")
        subprocess.call("pkill -9 -f wmediumd", shell=True)
        time.sleep(1)
        if net is not None:
            net.stop()
        clean_env()




def main():
    if len(sys.argv) != 9:
        print("Usage: script.py <experiment_id> <server_cpu> <fading_exp> <delay> <loss> <bw> <client_cpu> <medium_availability>")
        sys.exit(1)

    [experiment_id, server_cpu_v, fading_v, delay_v, loss_v, bw_v, client_cpu_v, medium_availability_v] = sys.argv[1:]

    # Conversion de types
    experiment_id = int(float(experiment_id))  # pour assurer 3 au lieu de 3.0
    server_cpu_v = float(server_cpu_v)
    fading_v = int(fading_v)
    loss_v = float(loss_v)
    bw_v = float(bw_v)
    client_cpu_v = float(client_cpu_v)
    medium_availability_v = float(medium_availability_v)

    clean_env()
    myNetwork(server_cpu_v=server_cpu_v, fading_v=fading_v, delay_v=delay_v, loss_v=loss_v,
              bw_v=bw_v, client_cpu_v=client_cpu_v, medium_availability_v=medium_availability_v,
              experiment_id=experiment_id)


if __name__ == "__main__":
    main()





