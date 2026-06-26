import socket
import struct
import requests
import json

ips = ["192.168.202.179", "192.168.202.247"]

# ============ Modbus TCP - Read Device Info ============
def read_modbus_device_id(ip, port=502):
    """Read Modbus Device ID using Function Code 43 (Read Device Identification)"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((ip, port))
        
        # Modbus TCP header + FC43 (Read Device Identification)
        # Transaction ID: 1, Protocol ID: 0, Length: 5, Unit ID: 1
        # FC: 43, MEI Type: 14 (Encapsulated Interface Transport), ReadDevID: 4 (Individual), Object ID: 0
        request = struct.pack('>HHHHBBB', 1, 0, 5, 1, 43, 14, 4) + struct.pack('B', 0)
        # Fix length
        request = struct.pack('>HHHH', 1, 0, len(request)-6, 1) + request[6:]
        sock.sendall(request)
        
        response = sock.recv(1024)
        if len(response) > 9:
            # Parse response
            mei_type = response[8]
            read_dev_id = response[9]
            conformity_level = response[10]
            more_follows = response[11]
            next_obj_id = response[12]
            num_objects = response[13]
            
            objects = {}
            offset = 14
            for i in range(num_objects):
                if offset + 2 > len(response):
                    break
                obj_id = response[offset]
                obj_len = response[offset + 1]
                offset += 2
                if offset + obj_len > len(response):
                    break
                obj_value = response[offset:offset+obj_len].decode('ascii', errors='replace')
                objects[obj_id] = obj_value
                offset += obj_len
            
            return {
                "conformity_level": conformity_level,
                "more_follows": more_follows,
                "objects": objects
            }
        sock.close()
    except Exception as e:
        return {"error": str(e)}
    return None

# ============ EtherNet/IP - List Identity ============
def enip_list_identity(ip, port=44818):
    """Send EtherNet/IP ListIdentity command to identify device"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect((ip, port))
        
        # EtherNet/IP CIP ListIdentity command
        # Command: 0x0063 (ListIdentity), Length: 0
        # Session Handle: 0, Status: 0, Sender Context: 0
        command = 0x0063
        length = 0
        header = struct.pack('<HHII', command, length, 0, 0)
        header += b'\x00' * 8  # Sender context (8 bytes)
        header += b'\x00' * 4  # Options (4 bytes)
        
        sock.sendall(header)
        response = sock.recv(1024)
        
        if len(response) >= 24:
            resp_command = struct.unpack('<H', response[0:2])[0]
            resp_length = struct.unpack('<H', response[2:4])[0]
            session_handle = struct.unpack('<I', response[4:8])[0]
            status = struct.unpack('<I', response[8:12])[0]
            
            # Parse identity response if present
            info = {
                "command": hex(resp_command),
                "length": resp_length,
                "session_handle": hex(session_handle),
                "status": status
            }
            
            if resp_length > 0 and len(response) >= 24 + resp_length:
                # Parse CIP identity item
                data = response[24:]
                if len(data) >= 6:
                    item_type = struct.unpack('<H', data[0:2])[0]
                    item_len = struct.unpack('<H', data[2:4])[0]
                    
                    if item_type == 0x0C and len(data) >= 4 + item_len:
                        identity = data[4:4+item_len]
                        if len(identity) >= 1:
                            protocol_version = struct.unpack('<H', identity[0:2])[0] if len(identity) >= 2 else 0
                            info["protocol_version"] = protocol_version
                            
                            # Skip to socket address (4 bytes after protocol version)
                            if len(identity) >= 8:
                                sin_family = struct.unpack('<H', identity[2:4])[0]
                                sin_port = struct.unpack('>H', identity[4:6])[0]
                                sin_addr = socket.inet_ntoa(identity[6:10])
                                info["ip_address"] = sin_addr
                                info["port"] = sin_port
                            
                            # Product name is at the end
                            # After socket address (16 bytes total from start), then vendor_id(2), dev_type(2), prod_code(2), revision(2), status(2), serial(4), name_len(1), name
                            if len(identity) >= 33:
                                vendor_id = struct.unpack('<H', identity[16:18])[0]
                                dev_type = struct.unpack('<H', identity[18:20])[0]
                                prod_code = struct.unpack('<H', identity[20:22])[0]
                                revision = f"{identity[22]}.{identity[23]}"
                                dev_status = struct.unpack('<H', identity[24:26])[0]
                                serial_num = struct.unpack('<I', identity[26:30])[0]
                                name_len = identity[30]
                                if len(identity) >= 31 + name_len:
                                    product_name = identity[31:31+name_len].decode('ascii', errors='replace')
                                else:
                                    product_name = "unknown"
                                
                                info["vendor_id"] = hex(vendor_id)
                                info["device_type"] = hex(dev_type)
                                info["product_code"] = hex(prod_code)
                                info["revision"] = revision
                                info["device_status"] = hex(dev_status)
                                info["serial_number"] = hex(serial_num)
                                info["product_name"] = product_name
            
            sock.close()
            return info
        sock.close()
    except Exception as e:
        return {"error": str(e)}
    return None

# ============ OpenPLC Login Attempt ============
def try_openplc_login(ip, port=8080):
    """Try to login to OpenPLC with default credentials"""
    try:
        s = requests.Session()
        # Get the login page first
        r = s.get(f"http://{ip}:{port}/login", timeout=10)
        
        # Try default credentials
        r = s.post(f"http://{ip}:{port}/login", data={"username": "openplc", "password": "openplc"}, timeout=10, allow_redirects=True)
        
        if "logout" in r.text.lower() or "dashboard" in r.text.lower() or r.url != f"http://{ip}:{port}/login":
            return {"login_success": True, "redirected_to": r.url, "content_snippet": r.text[:500]}
        else:
            return {"login_success": False, "status_code": r.status_code, "content_snippet": r.text[:300]}
    except Exception as e:
        return {"error": str(e)}

# ============ Probe Port 8888 (pigpiod) ============
def probe_pigpio(ip, port=8888):
    """Check if port 8888 is really pigpiod"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((ip, port))
        # pigpiod doesn't respond to HTTP - try sending a pigpio command
        # pigpio command 0 = CONNECT, no data
        sock.sendall(b'\x00\x00\x00\x00\x00\x00\x00\x00')
        response = sock.recv(1024)
        if response:
            return {"response_length": len(response), "response_hex": response.hex()[:100], "is_pigpiod": True}
        sock.close()
    except socket.timeout:
        return {"response": "timeout", "is_pigpiod": "likely (no response to raw data)"}
    except Exception as e:
        return {"error": str(e)}
    return None

# ============ Run all probes ============
for ip in ips:
    print(f"\n{'='*60}")
    print(f"Probing {ip}")
    print(f"{'='*60}")
    
    print(f"\n--- Modbus TCP (port 502) ---")
    modbus_info = read_modbus_device_id(ip)
    print(json.dumps(modbus_info, indent=2) if modbus_info else "No response")
    
    print(f"\n--- EtherNet/IP (port 44818) ---")
    enip_info = enip_list_identity(ip)
    print(json.dumps(enip_info, indent=2) if enip_info else "No response")
    
    print(f"\n--- Port 8888 probe ---")
    pigpio_info = probe_pigpio(ip)
    print(json.dumps(pigpio_info, indent=2) if pigpio_info else "No response")
    
    print(f"\n--- OpenPLC Login Attempt ---")
    login_info = try_openplc_login(ip)
    print(json.dumps(login_info, indent=2))

print("\nDone!")
