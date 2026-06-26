from pymodbus.client import ModbusTcpClient
import json

ips = ['192.168.202.179', '192.168.202.247']
all_data = {}

for ip in ips:
    print(f'Connecting to {ip}:502...')
    client = ModbusTcpClient(ip, port=502, timeout=5)
    if not client.connect():
        print(f'  FAILED - host unreachable')
        all_data[ip] = {'status': 'unreachable'}
        continue
    
    data = {}
    # Read Coils
    try:
        rr = client.read_coils(0, count=32, device_id=1)
        if not rr.isError():
            data['coils'] = [int(b) for b in rr.bits[:32]]
    except Exception as e:
        data['coils_error'] = str(e)
    
    # Read Discrete Inputs
    try:
        rr = client.read_discrete_inputs(0, count=32, device_id=1)
        if not rr.isError():
            data['discrete_inputs'] = [int(b) for b in rr.bits[:32]]
    except Exception as e:
        data['di_error'] = str(e)
    
    # Read Holding Registers
    try:
        rr = client.read_holding_registers(0, count=32, device_id=1)
        if not rr.isError():
            data['holding_registers'] = list(rr.registers[:32])
    except Exception as e:
        data['hr_error'] = str(e)
    
    # Read Input Registers
    try:
        rr = client.read_input_registers(0, count=32, device_id=1)
        if not rr.isError():
            data['input_registers'] = list(rr.registers[:32])
    except Exception as e:
        data['ir_error'] = str(e)
    
    client.close()
    all_data[ip] = data
    coils = data.get('coils', 'N/A')
    di = data.get('discrete_inputs', 'N/A')
    hr = data.get('holding_registers', 'N/A')
    ir = data.get('input_registers', 'N/A')
    print(f'  Coils: {coils}')
    print(f'  Discrete Inputs: {di}')
    print(f'  Holding Regs: {hr}')
    print(f'  Input Regs: {ir}')

with open('mbtget_latest.json', 'w') as f:
    json.dump(all_data, f, indent=2)
print('\nSaved to mbtget_latest.json')
