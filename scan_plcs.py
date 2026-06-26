import socket
import json
import sys
import time

def scan_ports(ip, ports, timeout=2):
    results = {}
    for port in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            result = sock.connect_ex((ip, port))
            if result == 0:
                # Try to grab banner
                banner = ""
                try:
                    sock.settimeout(3)
                    # Try sending an HTTP request for web ports
                    if port in (80, 8080, 8000, 8888, 443):
                        sock.sendall(b"GET / HTTP/1.0\r\nHost: " + ip.encode() + b"\r\n\r\n")
                    elif port in (21, 22, 23, 25, 102, 502):
                        pass  # Just read banner
                    banner = sock.recv(2048).decode('utf-8', errors='replace').strip()
                except:
                    banner = ""
                results[port] = {"state": "open", "banner": banner[:500]}
            else:
                results[port] = {"state": "closed"}
        except socket.timeout:
            results[port] = {"state": "timeout"}
        except Exception as e:
            results[port] = {"state": "error", "error": str(e)}
        finally:
            sock.close()
    return results

# Common ports + OT/ICS specific ports
common_ports = list(range(1, 1025))  # Well-known ports
ot_ports = [
    102,    # ISO-TSAP / Siemens S7comm
    502,    # Modbus TCP
    4840,   # OPC UA
    47808,  # BACnet
    44818,  # EtherNet/IP (CIP)
    2222,   # EtherNet/IP alt
    2404,   # IEC 61850
    20000,  # DNP3
    20001,  # DNP3 alt
    49152,  # ProConOS
    49153,
    49154,
    49155,
    49156,
    49157,
    49158,
    49159,
    49160,
    8080,   # HTTP alt
    8000,   # HTTP alt
    8888,   # HTTP alt
    161,    # SNMP
    162,    # SNMP Trap
    5353,   # mDNS
    1900,   # SSDP/UPnP
    41794,  # C-MORE HMI
    41795,  # C-MORE HMI
    4242,   # NVIDIA CUDA / some PLCs
    7777,   # Custom
    9999,   # Custom
]

all_ports = sorted(set(common_ports + ot_ports))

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
    results = scan_ports(ip, all_ports, timeout=1.5)
    open_ports = {p: r for p, r in results.items() if r["state"] == "open"}
    print(f"Open ports on {ip}:")
    for port, data in sorted(open_ports.items()):
        banner_info = f" - Banner: {data.get('banner', '')[:100]}" if data.get('banner') else ""
        print(f"  Port {port}: OPEN{banner_info}")
    all_results[ip] = results
    # Save intermediate results
    with open("scan_results.json", "w") as f:
        json.dump(all_results, f, indent=2)

print("\n\nDone! Results saved to scan_results.json")
