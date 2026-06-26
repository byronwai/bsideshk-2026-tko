"""
Modbus TCP Register Reader (mbtget-style)
Reads coils, discrete inputs, holding registers, and input registers
from OpenPLC instances via Modbus TCP protocol.
"""
from pymodbus.client import ModbusTcpClient
import struct
import sys
import time

IPS = ["192.168.202.179", "192.168.202.247"]
PORT = 502
UNIT_ID = 1

# Number of registers/points to read per type
NUM_COILS = 64         # %QX (outputs)
NUM_DISCRETE = 64      # %IX (inputs)
NUM_HOLDING = 64       # %QW (holding registers / analog outputs)
NUM_INPUT_REGS = 64    # %IW (input registers / analog inputs)


def format_coils(coils, start=0):
    """Format coil values in a readable table."""
    lines = []
    for i in range(0, len(coils), 8):
        row = coils[i:i+8]
        addr = start + i
        vals = "  ".join(f"{int(v):>2}" for v in row)
        hex_vals = " ".join(f"{int(v)}" for v in row)
        lines.append(f"  {addr:04d}-{addr+7:04d}:  {vals}   [{hex_vals}]")
    return "\n".join(lines)


def format_registers(registers, start=0):
    """Format register values in a readable table with decimal, hex, and float interpretations."""
    lines = []
    for i in range(0, len(registers), 4):
        row = registers[i:i+4]
        addr = start + i
        # Single register values
        dec_vals = "  ".join(f"{v:>6}" for v in row)
        hex_vals = "  ".join(f"0x{v:04X}" for v in row)
        
        # Try interpreting pairs as 32-bit floats (big-endian)
        float_str = ""
        if len(row) >= 2:
            try:
                float_val = struct.unpack('>f', struct.pack('>HH', row[0], row[1]))[0]
                if abs(float_val) < 1e10 and float_val == float_val:  # not NaN
                    float_str = f"  | float32[{addr}]:{float_val:.4f}"
            except:
                pass
        
        lines.append(f"  {addr:04d}-{addr+len(row)-1:04d}:  {dec_vals}  |  {hex_vals}{float_str}")
    return "\n".join(lines)


def read_all_modbus(ip, port=502, unit_id=1):
    """Read all Modbus data types from a device."""
    print(f"\n{'='*70}")
    print(f"  Modbus TCP Read - {ip}:{port}  (Unit ID: {unit_id})")
    print(f"{'='*70}")
    
    client = ModbusTcpClient(ip, port=port, timeout=5)
    
    if not client.connect():
        print(f"  [ERROR] Could not connect to {ip}:{port}")
        return None
    
    print(f"  Connected to {ip}:{port}")
    time.sleep(0.2)
    
    results = {}
    
    # ---- 1. Read Coils (FC 0x01) ----
    print(f"\n  -- Coils (FC 0x01) - {NUM_COILS} points starting at address 0 --")
    try:
        rr = client.read_coils(0, count=NUM_COILS, device_id=unit_id)
        if rr.isError():
            print(f"    [ERROR] {rr}")
        else:
            coils = rr.bits[:NUM_COILS]
            print(format_coils(coils, 0))
            results["coils"] = coils
    except Exception as e:
        print(f"    [ERROR] {e}")
    
    time.sleep(0.1)
    
    # ---- 2. Read Discrete Inputs (FC 0x02) ----
    print(f"\n  -- Discrete Inputs (FC 0x02) - {NUM_DISCRETE} points starting at address 0 --")
    try:
        rr = client.read_discrete_inputs(0, count=NUM_DISCRETE, device_id=unit_id)
        if rr.isError():
            print(f"    [ERROR] {rr}")
        else:
            discretes = rr.bits[:NUM_DISCRETE]
            print(format_coils(discretes, 0))
            results["discrete_inputs"] = discretes
    except Exception as e:
        print(f"    [ERROR] {e}")
    
    time.sleep(0.1)
    
    # ---- 3. Read Holding Registers (FC 0x03) ----
    print(f"\n  -- Holding Registers (FC 0x03) - {NUM_HOLDING} registers starting at address 0 --")
    try:
        rr = client.read_holding_registers(0, count=NUM_HOLDING, device_id=unit_id)
        if rr.isError():
            print(f"    [ERROR] {rr}")
        else:
            registers = rr.registers[:NUM_HOLDING]
            print(format_registers(registers, 0))
            results["holding_registers"] = registers
    except Exception as e:
        print(f"    [ERROR] {e}")
    
    time.sleep(0.1)
    
    # ---- 4. Read Input Registers (FC 0x04) ----
    print(f"\n  -- Input Registers (FC 0x04) - {NUM_INPUT_REGS} registers starting at address 0 --")
    try:
        rr = client.read_input_registers(0, count=NUM_INPUT_REGS, device_id=unit_id)
        if rr.isError():
            print(f"    [ERROR] {rr}")
        else:
            input_regs = rr.registers[:NUM_INPUT_REGS]
            print(format_registers(input_regs, 0))
            results["input_registers"] = input_regs
    except Exception as e:
        print(f"    [ERROR] {e}")
    
    client.close()
    print(f"\n  Connection closed.")
    return results


# ---- Main ----
all_data = {}
for ip in IPS:
    data = read_all_modbus(ip, PORT, UNIT_ID)
    if data:
        all_data[ip] = data

# ---- Summary comparison ----
if len(all_data) == 2:
    ip1, ip2 = IPS[0], IPS[1]
    print(f"\n\n{'='*70}")
    print(f"  COMPARISON: {ip1} vs {ip2}")
    print(f"{'='*70}")
    
    for reg_type, label in [("coils", "Coils"), ("discrete_inputs", "Discrete Inputs"), 
                             ("holding_registers", "Holding Registers"), ("input_registers", "Input Registers")]:
        if reg_type in all_data[ip1] and reg_type in all_data[ip2]:
            d1 = all_data[ip1][reg_type]
            d2 = all_data[ip2][reg_type]
            
            if reg_type in ("coils", "discrete_inputs"):
                # Compare bits
                diffs = [(i, int(d1[i]), int(d2[i])) for i in range(min(len(d1), len(d2))) if int(d1[i]) != int(d2[i])]
                print(f"\n  {label}: {len(diffs)} differences out of {min(len(d1), len(d2))} points")
                for addr, v1, v2 in diffs[:20]:
                    print(f"    Addr {addr:04d}: {ip1}={v1}  vs  {ip2}={v2}")
                if len(diffs) > 20:
                    print(f"    ... and {len(diffs)-20} more")
            else:
                # Compare registers
                diffs = [(i, d1[i], d2[i]) for i in range(min(len(d1), len(d2))) if d1[i] != d2[i]]
                print(f"\n  {label}: {len(diffs)} differences out of {min(len(d1), len(d2))} registers")
                for addr, v1, v2 in diffs[:20]:
                    print(f"    Addr {addr:04d}: {ip1}={v1} (0x{v1:04X})  vs  {ip2}={v2} (0x{v2:04X})")
                if len(diffs) > 20:
                    print(f"    ... and {len(diffs)-20} more")

print("\n\nDone!")
