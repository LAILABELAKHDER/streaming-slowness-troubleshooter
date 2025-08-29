#!/usr/bin/env python

import sys
import csv
import subprocess
import time

from mininet.node import OVSController, Host
from mininet.log import setLogLevel, info
from mn_wifi.net import Mininet_wifi
from mn_wifi.node import Station, OVSKernelAP
from mn_wifi.link import wmediumd
from mn_wifi.wmediumdConnector import interference
from pathlib import Path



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
        interfering_node.cmd(f'iperf -c {ap.IP()} -u -b {udp_rate} -t -1 -i 1 -p 5001 &')
    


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




def myNetwork(server_cpu_v, fading_v, delay_v, loss_v, bw_v, client_cpu_v, medium_availability_v, experiment_id):

    setLogLevel('info')

    net = Mininet_wifi(topo=None, build=False, link=wmediumd, wmediumd_mode=interference, ipBase='10.0.0.0/8')

    info('*** Adding controller\n')
    c0 = net.addController(name='c0', controller=OVSController)

    info('*** Adding AP and nodes\n')
    ap1 = net.addAccessPoint('ap1', cls=OVSKernelAP, ssid='ap1-ssid', channel='1', mode='g', position='477,241,0')
    server = net.addHost('server', cls=Host, ip='10.0.0.2', cpu=server_cpu_v)
    sta1 = net.addStation('sta1', ip='10.0.0.1', position='480,241,0', cpu=client_cpu_v)
    sta2 = net.addStation('sta2', ip='10.0.0.3', position='470,241,0', cpu=1)

    net.setPropagationModel(model="logDistance", exp=fading_v)

    info('*** Configuring wifi nodes\n')
    net.configureWifiNodes()

    net.addLink(server, ap1, loss=loss_v, delay=delay_v, bw=bw_v)
    net.addNAT(name='nat0', linkTo='ap1', ip='10.0.0.254').configDefault()

    info('*** Starting network\n')
    net.build()
    c0.start()
    ap1.start([c0])

    # Connect station to AP
    sta1.cmd('iw dev sta1-wlan0 connect ap1-ssid')

    # Configure interference traffic
    configure_interference(ap1, sta2, medium_availability_v)

    time.sleep(2)

    # Start nginx server
    server.cmd('nginx -c /home/laila-belakhdar/wemon2/nginx.conf1')
    server.cmd('nginx -t')
    server.cmd('nginx -s reload')
    time.sleep(3)

    # Ping test
    print('Starting the ping test to server')
    ping_result = sta1.cmd(f'ping -c 200 {server.IP()}')
    print(ping_result) 

    test_port = 5002

    # TCP Downlink
    info('*** TCP Downlink (server -> sta1)\n')
    sta1.cmd(f'iperf -s -D -p {test_port}')
    time.sleep(1)
    downlink_tcp = server.cmd(f'iperf -c {sta1.IP()} -p {test_port} -t 10')
    print('TCP Downlink result:', downlink_tcp)
    sta1.cmd('pkill iperf')

    # TCP Uplink
    info('*** TCP Uplink (sta1 -> server)\n')
    server.cmd(f'iperf -s -D -p {test_port}')
    time.sleep(1)
    uplink_tcp = sta1.cmd(f'iperf -c {server.IP()} -p {test_port} -t 10')
    print('TCP Uplink result:', uplink_tcp)
    server.cmd('pkill iperf')

    # UDP Downlink
    info('*** UDP Downlink (server -> sta1)\n')
    server.cmd(f'iperf -s -u -D -p {test_port}')
    udp_downlink = sta1.cmd(f'iperf -c {server.IP()} -u -b 10M -p {test_port} -t 10')
    print('UDP Downlink result:', udp_downlink)
    server.cmd('pkill iperf')

    # UDP Uplink
    info('*** UDP Uplink (sta1 -> server)\n')
    sta1.cmd(f'iperf -s -u -D -p {test_port}')
    udp_uplink = server.cmd(f'iperf -c {sta1.IP()} -u -b 10M -p {test_port} -t 10')
    print('UDP Uplink result:', udp_uplink)
    sta1.cmd('pkill iperf')

    # Save results
    with open('results_final.csv', 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            experiment_id,
            udp_uplink,
            udp_downlink,
            uplink_tcp,
            downlink_tcp,
            ping_result
        ])

    


    downloads = Path.home() / "Downloads"


    for video_id in ['1', '2', '3']:
        print(f"🎬 Lancement vidéo {video_id}")
        previous_files = set(downloads.glob(f"videoMetrics_scenario_{experiment_id}_{video_id}.json"))

        try:
          subprocess.run(
            ['sudo', '-u', 'laila-belakhdar','python3', '/home/laila-belakhdar/wemon-video/vvautomation.py', str(experiment_id), video_id],
            check=True
        )
        
            
        except subprocess.CalledProcessError as e:
          print(f"❌ Erreur lors de l’exécution de vvautomation.py pour vidéo {video_id}: {e}")
          break

        try:
          
          latest_json = wait_for_new_combined_json(previous_files,experiment_id, video_id)

          print(f"✅ Fichier JSON détecté : {latest_json}")
        except TimeoutError as e:
           print(f"❌ {e}")
           break


    net.stop()
    open('/tmp/mininet_done.flag', 'a').close()



def main():
    if len(sys.argv) != 9:
        print("Usage: python network2.py <experiment_id> <server_cpu> <fading> <delay> <loss> <bw> <client_cpu> <medium_availability>")
        sys.exit(1)

    experiment_id = int(sys.argv[1])
    server_cpu = float(sys.argv[2])
    fading = int(sys.argv[3])
    delay = sys.argv[4]
    loss = float(sys.argv[5])
    bw = float(sys.argv[6])
    client_cpu = float(sys.argv[7])
    medium_availability = float(sys.argv[8])

    myNetwork(
        server_cpu_v=server_cpu,
        fading_v=fading,
        delay_v=delay,
        loss_v=loss,
        bw_v=bw,
        client_cpu_v=client_cpu,
        medium_availability_v=medium_availability,
        experiment_id=experiment_id
    )


if __name__ == '__main__':
    main()
