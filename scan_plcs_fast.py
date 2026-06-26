import socket
import json
import concurrent.futures
import time

def scan_port(ip, port, timeout=1.5):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        result = sock.connect_ex((ip, port))
        if result == 0:
            banner = ""
            try:
                sock.settimeout(2)
                if port in (80, 8080, 8000, 8888, 443):
                    sock.sendall(b"GET / HTTP/1.0\r\nHost: " + ip.encode() + b"\r\n\r\n")
                banner = sock.recv(2048).decode('utf-8', errors='replace').strip()
            except:
                banner = ""
            return (port, {"state": "open", "banner": banner[:500]})
        else:
            return (port, {"state": "closed"})
    except socket.timeout:
        return (port, {"state": "timeout"})
    except Exception as e:
        return (port, {"state": "error", "error": str(e)})
    finally:
        sock.close()

# Focus on common and OT/ICS ports
ports = [
    20, 21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 161, 162,
    389, 443, 445, 465, 514, 515, 587, 623, 636, 873, 990, 992, 993,
    995, 1024, 1080, 1099, 1433, 1434, 1521, 1883, 1999, 2049, 2222,
    3306, 3389, 4000, 4001, 4072, 4443, 4840, 4843, 5060, 5222,
    5353, 5432, 5900, 5901, 6000, 6379, 7000, 7001, 7077, 7777,
    8000, 8008, 8080, 8081, 8082, 8083, 8088, 8443, 8800, 8888,
    9000, 9090, 9091, 9100, 9999, 10000, 11211, 15672, 18888,
    # OT/ICS specific
    102,  # ISO-TSAP / Siemens S7comm
    502,  # Modbus TCP
    4840, # OPC UA
    47808,# BACnet
    44818,# EtherNet/IP (CIP)
    2404, # IEC 61850
    20000,# DNP3
    20001,# DNP3 alt
    2222, # EtherNet/IP
    49152, 49153, 49154, 49155, 49156, 49157, 49158, 49159, 49160,
    41794, 41795, # C-MORE HMI
    161, 162, # SNMP
    5353,  # mDNS
    1900,  # SSDP/UPnP
    4242,  # Some PLCs
]

ips = [
    "192.168.202.179",
    "192.168.202.247",
    "192.168.202.241",
]

all_results = {}
for ip in ips:
    print(f"\n{'='*60}")
    print(f"Scanning {ip}...")
    print(f"{'='*60}")
    start = time.time()
    open_ports = {}
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
        futures = {executor.submit(scan_port, ip, p): p for p in ports}
        for future in concurrent.futures.as_completed(futures):
            port, data = future.result()
            if data["state"] == "open":
                open_ports[port] = data
                banner_info = f" - {data.get('banner', '')[:100]}" if data.get('banner') else ""
                print(f"  Port {port}: OPEN{banner_info}")
    
    elapsed = time.time() - start
    print(f"  Scan completed in {elapsed:.1f}s - {len(open_ports)} open ports")
    all_results[ip] = {"open_ports": open_ports}
    
    # Save intermediate
    with open("scan_results.json", "w") as f:
        json.dump(all_results, f, indent=2)

print("\n\nDone! Results saved to scan_results.json")
print(json.dumps(all_results, indent=2))
