# TKO Village — ICS/OT Security Workshop & Assessment Notes

> **Event:** Bsides Hong Kong 2026 — TKO Village Technical Deep Dive & Demonstration (Ricardo plc)  
> **Date:** June 26, 2026  
> **Lab Reference:** [ics-tko-village.md](https://github.com/0x4a756a75/ics-security/blob/main/lab/ics-tko-village.md)  
> **Assessment Method:** Nmap intense scan + Modbus TCP (pymodbus/mbtget) + OpenPLC webserver dump  
> **Frameworks:** MITRE ATT&CK for ICS, IEC 62443 / ISA 62443, TS 50701, NIST SP 800-82, Purdue Model

---

## 1. OT/ICS Fundamentals (Workshop Lecture)

### 1.1 Terms & Definitions

- **IT (Information Technology)** — Enterprise computing systems; prioritizes confidentiality and integrity
- **OT (Operational Technology)** — Hardware/software that monitors/controls physical devices; prioritizes safety and availability
- **ICS (Industrial Control Systems)** — Umbrella term for control systems used in industrial processes
- **SCADA (Supervisory Control and Data Acquisition)** — Remote monitoring/control of distributed assets (pipelines, grids)
- **DCS (Distributed Control System)** — Localized control within a single facility (refineries, plants)
- **PLC (Programmable Logic Controller)** — Ruggedized computer for real-time control of sensors/actuators
- **RTU (Remote Terminal Unit)** — Data acquisition device connected to SCADA over long distances
- **HMI (Human Machine Interface)** — Operator dashboard for process visualization and control
- **SIS (Safety Instrumented System)** — Independent safety layer that brings process to safe state
- **Historian** — Time-series database for process data logging and analysis
- **EWS (Engineering Workstation)** — PC used to program/configure PLCs and DCS controllers

> PLC = computer with similar architecture (CPU, memory, I/O), but ruggedized for industrial environments. Connected directly to sensors and actuators. Programmed via structured text (ST), ladder logic, etc.

### 1.2 IT vs OT — Key Differences

| Dimension | IT Systems | OT Systems |
|-----------|-----------|-----------|
| **Performance** | Non real-time; high throughput; delay/jitter acceptable | Real-time; time-critical; modest throughput; **no delay/jitter tolerance** |
| **Availability** | Rebooting is acceptable; deficiencies often tolerated | Rebooting **may not be acceptable**; requires redundant systems; outages planned days/weeks in advance; exhaustive pre-deployment testing |
| **Risk Management** | Data confidentiality & integrity paramount; fault tolerance less important; impact = delay of business ops | **Human safety paramount**; fault tolerance essential; impact = regulatory non-compliance, environmental damage, **loss of life** |
| **Security Model** | CIA (Confidentiality, Integrity, Availability) | **S-CIA** (Safety first, then CIA); typically no encryption to guarantee determinism and integrity |
| **Lifecycle** | 3-5 year refresh cycle | **10-20+ years** without reboot; rarely patched |
| **Attack Surface** | Internet-facing; script kiddies common | Isolated (historically air-gapped); IT→OT is primary attack path; APT-like persistence |

> **OT Rationale — Why OT is Different:**  
> OT systems prioritize **operational safety over system safety**. Encryption adds latency and complexity that can break real-time control loops. Historically, IT and OT were **air-gapped** — only specific data crossed to the IT network for KPI monitoring. IT/OT convergence has eliminated this gap, creating the primary attack vector: **lateral movement from IT to OT**. OT systems are likely already compromised and waiting (APT-like). Disgruntled employees planting logic bombs is also a documented OT incident cause.

### 1.2.1 Air Gap Erosion Timeline

The Fortinet white paper maps the evolution of OT connectivity and security risk:

| Era | Technology | Connectivity | Operational Benefit | Security Exposure |
|-----|------------|-------------|--------------------|--------------------|
| **1980s-1990s** | Proprietary ICS | Fully air-gapped | Manual, local ops | Low |
| **2000s** | Ethernet, Modbus TCP | Remote access (VPNs) | Remote ops, analytics | Growing |
| **2010s** | IoT, IIoT | IT-OT bridges, DMZs | Real-time optimization | High |
| **2020s-Now** | Cloud, AI/ML, SaaS | Fully connected (IT-OT-cloud) | Full automation | **Systemic** |

> **TKO Village Context:** The village sits at the **2000s era** — using Modbus TCP (introduced in the 2000s) with no DMZ, no segmentation, and no security controls. This is equivalent to an industrial network before IT/OT security practices were widely adopted. Cyberattacks on OT systems **surged by 73%** last year (Fortinet 2025 Threat Landscape Report).

### 1.2.2 OT Cybersecurity Maturity Model

From the Fortinet 2025 State of OT Report — organizations progress through 5 maturity levels:

| Level | Description | 2025 Adoption | TKO Village |
|-------|-------------|-------------|-------------|
| **0** | No segmentation or visibility | 22% | **Village is here** — flat network, no monitoring |
| **1** | Visibility and segmentation established | 35% | Target for village — add firewall + asset discovery |
| **2** | Access and profiling established | 23% | Add NAC + device profiling |
| **3** | Predictive behavior established | 13% | Anomaly detection on Modbus traffic |
| **4** | Orchestration and automation | 21% | SOAR with automated response playbooks |

> **Key Statistics:** Only 26% of organizations have established visibility and segmentation (Level 1+). 44% lack ICS/OT-specific incident response. Only 12% have extensive network monitoring. 52.6% of OT security workforce has ≤5 years experience.

### 1.3 History of OT Incidents

Key incidents from the Fortinet OT Security white paper timeline:

| Year | Incident | Attack Vector |
|------|----------|--------------|
| 2010 | **Stuxnet** disrupts Iranian nuclear centrifuges | Malware (USB) |
| 2013 | Michigan traffic light hacked | Device vulnerability |
| 2014 | German steel mill furnace destroyed | Phishing → IT→OT lateral |
| 2015 | **Ukraine power grid** knocked offline | Malware (BlackEnergy) |
| 2016 | Maersk shipping global shutdown ($250M) | Ransomware (NotPetya) |
| 2017 | **Trisis/Triton** — malware targeting SIS | Malware |
| 2019 | Oldsmar Tampa water supply poisoning attempt | Internal threat |
| 2020 | SolarWinds supply chain compromise | Supply chain |
| 2021 | **Colonial Pipeline** ransomware shutdown | Ransomware |
| 2022 | Ukraine power grid attacked again | Malware (Industroyer2) |

Recent ICS-specific malware (Fortinet 2025 Threat Report):
- **FrostyGoop** — targets technology used by 46,000+ internet-enabled ICS devices worldwide
- **PIPEDREAM** — first ICS malware with ability to scale attacks across systems and sectors
- **Volt Typhoon** — nation-state APT targeting critical infrastructure (referenced in workshop slides)

> **OT Rationale — Relevance to TKO Village:**  
> The Michigan traffic light hack (2013) directly mirrors our village — a PLC controlling traffic lights accessible via unauthenticated Modbus TCP. The Oldsmar water incident shows how an operator could change chemical dosing remotely. Our village has the same vulnerability class: **unauthenticated protocol access allows an attacker to change physical outputs (lights) without any credentials.**

*Source: [Fortinet OT Security White Paper](https://www.fortinet.com/content/dam/fortinet/assets/white-papers/wp-solution-guide-to-ot-cybersecurity.pdf)*

### 1.4 Cyber Threats to OT

| Threat Category | Description | TKO Village Relevance |
|----------------|-------------|----------------------|
| **Not evolving** | Systems rarely updated once deployed; OS not patched; protocols (Modbus, DNP3, OPC) lack security | OpenPLC runs on unpatched Raspberry Pi; all 3 protocols unauthenticated |
| **Complexity & interdependencies** | Highly interconnected → increased attack surface; complex detection | Two PLCs control interdependent districts; attacking one affects city-wide logic |
| **Lack of visibility** | No monitoring of OT network traffic | No IDS/IPS between PLCs and network; Modbus traffic is cleartext and sniffable |
| **Industrial systems not designed with cyber risks** | Safety culture prioritizes physical safety, not cyber | PLC programs focus on traffic light sequencing, not input validation |
| **Supply chain vulnerabilities** | Third-party components, vendor remote access | OpenPLC is open-source software running on commodity hardware |
| **ICS/OT-specific malware** | Stuxnet, Havex, BlackEnergy, Trisis, Industroyer2, **Volt Typhoon** | OpenPLC's Modbus implementation could be targeted by similar protocol-level attacks |

---

## 2. Railway Industry Context (Workshop Examples)

### 2.1 Real-World Railway Architecture (MTR Example)

The workshop used Hong Kong MTR as a real-world example:

- **Track system** — Each line has track circuits; cross-track communication for safety
- **Power system** — Separate from track system (segregation)
- **CCTV / Passenger Info** — Separate network segment
- **APG (Automatic Platform Gates)** — Platform screen doors
- **Interlocking system** — Controls point machines (track direction switching); sequence: check arrival → open doors → safety interlock
- **Point machine** — Changes train direction; has its own interlocking (not purely mechanical)

> Each component may be from a different supplier, requiring detailed interface plans for integration.

### 2.2 Railway Cyber Incidents (ENISA 2024)

From the ENISA 2024 Report — Transport sector = 11% of all incidents (2nd highest after Public Admin at 19%):

| Date | Country | Incident |
|------|---------|----------|
| Jan 2021 | USA | Ransomware on short line rail operator OneTRAX |
| Jul 2021 | Iran | Hackers breached rail network, disrupted service |
| Aug 2021 | UK | Northern's ticket machines hit by ransomware |
| Oct 2021 | France | Transport giant exposed 57,000 employees' data + source code |
| Dec 2021 | Canada | Toronto subway hacked |
| Feb 2022 | Belarus | Activists fired ransomware at state-run railway |
| Jun 2022 | Latvia | SJSR targeted with DDoS by pro-Russian hacktivists |
| Oct 2022 | Denmark | Train network stalled by subcontractor cyberattack |

> **OT Rationale:** Railway systems share the same PLC/SCADA architecture as our village. The Denmark incident shows how attacking a **subcontractor** (supply chain) can cascade to operational shutdown. In our village, attacking the OpenPLC webserver (port 8080) could stop PLC execution entirely.

---

## 3. Security Architecture & Best Practices

### 3.1 Purdue Model (Reference Architecture)

The workshop presented the Purdue Enterprise Reference Architecture for OT segmentation:

| Level | Name | Components | Network Zone |
|-------|------|-----------|-------------|
| **0** | Physical Process | Sensors, Actuators | OT — Device level |
| **1** | Basic Control | PLCs, RTUs, DCS Controllers, SIS | OT — Control level |
| **2** | Supervisory Control | SCADA, HMIs | OT — Supervisory level |
| **3** | Manufacturing Operations | Workstations, Historians, I/O Servers | OT — Operations level |
| **3.5** | DMZ | Patch Server, Historian Mirror, Jump Server | **IT/OT Boundary** |
| **4** | Enterprise Network | Web, Email, DNS Servers | IT — Enterprise level |

> **TKO Village vs Purdue Model:**  
> Our village **completely lacks Purdue Model segmentation**. Both PLCs are at Level 1 (Basic Control) but are directly reachable from any network position — there is no DMZ, no firewall, no jump server. In a real deployment, Level 1 devices should never be directly accessible from Level 4 (Enterprise) or external networks.

### 3.2 Compliance Frameworks

| Standard | Scope | Village Relevance |
|----------|-------|------------------|
| **IEC 62443 / ISA 62443** | Industrial automation security lifecycle | Village lacks zone segmentation (IEC 62443-3-2) and conduit security |
| **TS 50701** | Railway cybersecurity engineering | Real railway equivalent of village traffic light system |
| **NIST SP 800-82** | Guide to ICS security | Recommends defense-in-depth, network segmentation — absent in village |
| **NERC-CIP** | North American electric reliability | Goals-based; village has no ESP, no system security management |
| **NIS2 Directive** | EU critical infrastructure security | Risk-based; village has no incident response capability |
| **IACS UR E26/E27** | Maritime cyber resilience (ships built after Jan 2024) | Village lacks baseline cyber resilience of shipboard systems |
| **O-PAS** | Open Process Automation Standard | Requires ISA/IEC 62443-4-2 SL2 minimum — village fails |

### 3.2.1 IEC 62443 Foundational Requirements (FRs)

The IEC 62443 standard defines 7 Foundational Requirements for IACS security:

| FR | Requirement | Village Status |
|----|-------------|---------------|
| **FR 1** | Identification & Authentication Control | **FAIL** — default creds, no MFA, no auth on protocols |
| **FR 2** | Use Control | **FAIL** — single admin account, no RBAC |
| **FR 3** | System Integrity | **FAIL** — unpatched OS, no integrity monitoring |
| **FR 4** | Data Confidentiality | **FAIL** — plaintext HTTP, cleartext Modbus/DNP3 |
| **FR 5** | Restricted Data Flow | **FAIL** — no firewalls, no segmentation, no DMZ |
| **FR 6** | Timely Response to Events | **FAIL** — no logging, no SIEM, no incident response |
| **FR 7** | Resource Availability | **PARTIAL** — PLC running but no redundancy or backup |

### 3.2.2 SANS ICS 5 Critical Controls

From the Fortinet white paper appendix mapping:

| # | Control | Description | Village Status |
|---|---------|-------------|---------------|
| 1 | **Defensible Architecture** | Network segmentation, DMZs, Purdue Model | **Not implemented** — flat network |
| 2 | **ICS Network Visibility & Monitoring** | Asset discovery, traffic analysis, IDS | **Not implemented** — no monitoring |
| 3 | **Secure Remote Access** | MFA, jump servers, session recording | **Not implemented** — direct HTTP access |
| 4 | **Risk-Based Vulnerability Management** | Patching, virtual patching, vulnerability scanning | **Not implemented** — no patching process |
| 5 | (Implied) **Incident Response** | Detection, response, recovery | **Not implemented** — 44% of orgs also lack this |

### 3.3 Defense-in-Depth Best Practices

From the workshop:
1. Design for security from the start
2. Use layered defenses (defense-in-depth)
3. Segment networks
4. Standardize configurations
5. Follow least privilege principles
6. Ensure patch and update management
7. Monitor and log
8. Plan for resilience

### 3.4 Testing Approaches

| Approach | Description | Village Context |
|----------|-------------|----------------|
| **Black Box** | No prior knowledge; guess the system | We performed this initially — discovered IP→service mapping ourselves |
| **Grey Box** | Partial knowledge provided | Using the GitHub lab documentation to correlate findings |
| **White Box** | Full knowledge; reduces downtime | Most appropriate for OT — minimizes operational risk during testing |

> **OT Rationale:** OT environments fear downtime more than IT. Brownfield deployments (existing systems) may only have 2-hour maintenance windows (e.g., after trains stop running). White-box testing reduces discovery time and operational risk. Passive scanning is preferred over active scanning — aggressive scanning can crash legacy PLCs (over 5V can burn components).

---

## 4. TKO Village Technical Assessment

### 4.1 System Summary

| Property | RPI Orange (.179) | RPI Purple (.247) | Third Device (.241) |
|----------|-------------------|-------------------|---------------------|
| **Role** | Electricity Tower + Store controller | Traffic Light + Road Light controller | Unknown |
| **MAC** | D8:3A:DD:89:07:B4 (Raspberry Pi) | E4:5F:01:6E:9F:70 (Raspberry Pi) | BA:3D:33:3A:B2:FD (Unknown) |
| **OS** | Linux 5.14 - 6.8 | Linux 5.14 - 6.8 | Unknown |
| **Open Ports** | 502, 8080, 8888, 20000, 44818 | 502, 8080, 8888, 20000, 44818 | None (all TCP closed) |
| **PLC Program** | OpenPLC O (38774.st) | OpenPLC P (753440.st) | N/A |
| **Default Creds** | `openplc` / `openplc` | `openplc` / `openplc` | N/A |
| **Uptime** | ~16 days | ~15 days | N/A |

### 4.2 Village Component Map

| Component | Type | D1 | D2 | D3 |
|-----------|------|-----|-----|-----|
| Traffic Light (TL) | Light (G/Y/R) | D1-TL | D2-TL | |
| Road Light (RL) | Light | D1-RL | D2-RL | |
| Pedestrian Light (PL) | Light (Blue) | D1-PL | | |
| Pedestrian Button (PB) | Button | | D2-PB (R/B) | |
| SIS Button (PB) | Button | D1-PB (R/B) | | |
| Electricity Tower (ET) | Light (R/G) | D1-ET | D2-ET | D3-ET |
| Japanese Restaurant (J) | Light | | | D3-JE/JG/JU |
| 7/11 | Light | | | D3-711E/G/U |
| Ice Cream (IC) | Light | | | D3-ICE/ICG |
| McDonald's (MD) | Light | | | D3-MDG/MDU |

### 4.3 Controller Assignment

| Controller | IP | Program | Controls | Inputs |
|------------|----|---------|----------|--------|
| **RPI Purple** | .247 | OpenPLC P | D1-TL, D1-RL, D1-PL, D2-TL, D2-RL, D3-ICE, D3-MD | D2-PB (Pedestrian Button) |
| **RPI Orange** | .179 | OpenPLC O | D1-ET, D2-ET, D3-ET, D3-711, D3-J | D1-PB (SIS Button) |

---

## 5. Open Ports & Protocol Analysis

### 5.1 Port Summary

| Port | Service | Protocol | OT Role | Authentication |
|------|---------|----------|---------|---------------|
| **502** | Modbus TCP | TCP | PLC coil/register R/W | **None** |
| **8080** | OpenPLC Webserver | HTTP | Web management (Werkzeug 2.3.7/Python 3.11.2) | Default creds only |
| **8888** | pigpiod | TCP | Direct GPIO hardware control | **None** |
| **20000** | DNP3 | TCP | SCADA remote monitoring/control | **None** |
| **44818** | EtherNet/IP (CIP) | TCP | Allen-Bradley industrial protocol | **None** |

### 5.2 Protocol Security Rationale

| Protocol | Year | Design Flaw | Attack Impact on Village |
|----------|------|-------------|------------------------|
| **Modbus TCP** | 1979 | No authentication, no encryption, no message integrity | Attacker can read/write coils to force all traffic lights GREEN or all electricity towers RED |
| **DNP3** | 1993 | Originally no auth (DNP3 Secure Auth added later, not implemented in OpenPLC) | Attacker can send SCADA control commands to manipulate outputs |
| **EtherNet/IP** | 2001 | CIP Security optional, not enabled in OpenPLC | Attacker can issue CIP commands to read/modify PLC data |
| **pigpiod** | — | No authentication on GPIO daemon | Attacker can directly toggle GPIO pins, bypassing PLC logic entirely |
| **HTTP (Werkzeug)** | — | No HTTPS, default credentials, SQL injection | Attacker can stop/start PLC, upload malicious programs, extract .st source code |

> **OT Rationale:** These protocols were designed in an era of **air-gapped networks** where physical access was the security boundary. The "Not evolving" threat category is directly visible here — Modbus (1979) still has zero security mechanisms. In a real substation, these protocols would be protected by firewalls and DMZs (Purdue Level 3.5). The village eliminates all network segmentation, making every protocol directly exploitable — exactly like the Michigan traffic light hack (2013).

---

## 6. Modbus TCP Register Read (mbtget)

Read via `pymodbus` on port 502, Unit ID 1. Values are point-in-time snapshots — traffic light programs cycle continuously.

### 6.1 RPI Orange (.179) — Coils (FC 0x01) — Digital Outputs

| Addr | %QX | Variable | Physical Component | Value | Meaning |
|------|-----|----------|-------------------|-------|---------|
| 0 | %QX0.0 | D1_ET_Green | D1 Electricity Tower - Green | 1 | ON |
| 1 | %QX0.1 | D1_ET_Red | D1 Electricity Tower - Red | 0 | OFF |
| 2 | %QX0.2 | D2_ET_Green | D2 Electricity Tower - Green | 1 | ON |
| 3 | %QX0.3 | D2_ET_Red | D2 Electricity Tower - Red | 0 | OFF |
| 4 | %QX0.4 | D3_ET_Green | D3 Electricity Tower - Green | 1 | ON |
| 5 | %QX0.5 | D3_ET_Red | D3 Electricity Tower - Red | 0 | OFF |
| 6 | %QX0.6 | D3_711 | D3 7/11 Store | 1 | ON |
| 7 | %QX0.7 | D3_J | D3 Japanese Restaurant | 1 | ON |

**State:** All 3 electricity towers show GREEN (power on), stores are lit. This controller manages the "power/utility" district.

### 6.2 RPI Purple (.247) — Coils (FC 0x01) — Digital Outputs

| Addr | %QX | Variable | Physical Component | Value | Meaning |
|------|-----|----------|-------------------|-------|---------|
| 0 | %QX0.0 | D1_TL_Green | D1 Traffic Light - Green | 1 | ON (GO) |
| 1 | %QX0.1 | D1_TL_Yellow | D1 Traffic Light - Yellow | 0 | OFF |
| 2 | %QX0.2 | D1_TL_Red | D1 Traffic Light - Red | 0 | OFF |
| 3 | %QX0.3 | D1_RL | D1 Road Light | 1 | ON |
| 4 | %QX0.4 | D1_PL | D1 Pedestrian Light | 0 | OFF |
| 5 | %QX0.5 | D2_TL_Green | D2 Traffic Light - Green | 1 | ON (GO) |
| 6 | %QX0.6 | D2_TL_Yellow | D2 Traffic Light - Yellow | 0 | OFF |
| 7 | %QX0.7 | D2_TL_Red | D2 Traffic Light - Red | 0 | OFF |
| 8 | %QX1.0 | D2_RL | D2 Road Light | 1 | ON |

**State:** Both traffic lights in GREEN phase. Road lights ON. Pedestrian light OFF (vehicle priority).

### 6.3 Discrete Inputs (FC 0x02) — Both RPIs

| Addr | RPI Orange (.179) | RPI Purple (.247) | Physical Component |
|------|--------------------|-------------------|--------------------|
| 0 | 1 (ON) | 1 (ON) | D1-PB (SIS) / D2-PB (Pedestrian) |
| 1 | 1 (ON) | 1 (ON) | D1-PB / D2-PB |
| 2-31 | 0 | 0 | (unused) |

### 6.4 Registers (FC 0x03 & FC 0x04)

All holding and input registers = **0** on both systems. Village uses only digital (BOOL) I/O — no analog values.

> **OT Rationale — Modbus Attack Scenarios:**  
> An attacker with network access to port 502 can:  
> 1. **Force all traffic lights GREEN** → traffic collision (mirrors Michigan 2013 hack)  
> 2. **Force all electricity towers RED** → simulated grid failure  
> 3. **Toggle pedestrian light during green phase** → pedestrian confusion  
> 4. **Read SIS button state** → know when safety override is pressed  
> 5. **Write to coils to override PLC logic** → bypass safety interlocks  
> Modbus has **no function code to distinguish read vs write authorization** — any client can write to any coil.

---

## 7. OpenPLC Webserver Dump

Full page-by-page dump captured via authenticated session (`openplc/openplc`).

### 7.1 Dashboard

| Property | RPI Orange (.179) | RPI Purple (.247) |
|----------|-------------------|-------------------|
| Status | Running | Running |
| Program | OpenPLC O | OpenPLC P |
| File | 38774.st | 753440.st |
| Uploaded | Apr 16, 2024 | Apr 18, 2024 |

Runtime logs confirm: Modbus on :502, DNP3 on :20000, EtherNet/IP on :44818, Interactive Server on :43628. No slave devices configured (mbconfig.cfg not found). Persistent storage disabled.

### 7.2 Monitoring (Real-Time I/O)

**RPI Orange (.179) — 8 BOOL outputs (Program O):**

| Point Name | Location | Value |
|------------|----------|-------|
| D1_ET_Green | %QX0.0 | FALSE |
| D1_ET_Red | %QX0.1 | TRUE |
| D2_ET_Green | %QX0.2 | FALSE |
| D2_ET_Red | %QX0.3 | TRUE |
| D3_ET_Green | %QX0.4 | FALSE |
| D3_ET_Red | %QX0.5 | TRUE |
| D3_711 | %QX0.6 | TRUE |
| D3_J | %QX0.7 | TRUE |

**RPI Purple (.247) — 9 BOOL outputs (Program P):**

| Point Name | Location | Value |
|------------|----------|-------|
| D1_TL_Green | %QX0.0 | FALSE |
| D1_TL_Yellow | %QX0.1 | FALSE |
| D1_TL_Red | %QX0.2 | TRUE |
| D1_RL | %QX0.3 | TRUE |
| D1_PL | %QX0.4 | TRUE |
| D2_TL_Green | %QX0.5 | FALSE |
| D2_TL_Yellow | %QX0.6 | FALSE |
| D2_TL_Red | %QX0.7 | TRUE |
| D2_RL | %QX1.0 | TRUE |

> Values differ from Modbus read because captures were at different times — traffic light programs cycle continuously.

### 7.3 Settings (Both RPIs)

| Setting | Value |
|---------|-------|
| Hostname | raspberryypi |
| Modbus Server | Enabled, port 502 |
| DNP3 Server | Enabled, port 20000 |
| EtherNet/IP Server | Enabled, port 44818 |
| Persistent Storage | Disabled (rate 10) |

### 7.4 Users (Both RPIs)

Single account: `openplc` / `openplc@openplc.com` — no role separation.

### 7.5 Hardware

Both RPIs configured with **Raspberry Pi** hardware layer for direct GPIO I/O.

### 7.6 Slave Devices

None configured on either PLC. Addressing starts at %X100.0, %IW100, %QX100.0, %QW100.

---

## 8. GPIO Pin Mapping (from Lab Documentation)

### 8.1 RPI Orange (.179) — Program O

| GPIO | %QX | Variable | Component | Wire Color | Resistor |
|------|-----|----------|-----------|------------|----------|
| O8 | %QX0.0 | D1_ET_Red | D1 ET - Red | Red | 200Ω (2//) |
| O10 | %QX0.1 | D1_ET_Green | D1 ET - Green | Green | 200Ω (2//) |
| O16 | %QX0.2 | D2_ET_Red | D2 ET - Red | Red | 200Ω (2//) |
| O18 | %QX0.3 | D2_ET_Green | D2 ET - Green | Green | 200Ω (2//) |
| O22 | %QX0.4 | D3_ET_Red | D3 ET - Red | Red | 200Ω (2//) |
| O24 | %QX0.5 | D3_ET_Green | D3 ET - Green | Green | 200Ω (2//) |
| O26 | %QX0.6 | D3_711 | D3 7/11 Store | Yel/Org/Purple | 200Ω (2//) |
| O32 | %QX0.7 | D3_J | D3 Japanese Rest. | Org/Yellow | 220Ω |

Inputs: I3 = D1-PB (SIS Red), I5 = D1-PB (SIS Blue)

### 8.2 RPI Purple (.247) — Program P

| GPIO | %QX | Variable | Component | Wire Color | Resistor |
|------|-----|----------|-----------|------------|----------|
| O8 | %QX0.0 | D1_TL_Green | D1 TL - Green | Green | 220Ω |
| O10 | %QX0.1 | D1_TL_Yellow | D1 TL - Yellow | Yellow | 220Ω |
| O16 | %QX0.2 | D1_TL_Red | D1 TL - Red | Red | 220Ω |
| O18 | %QX0.3 | D1_RL | D1 Road Light | White | 100Ω |
| O22 | %QX0.4 | D1_PL | D1 Pedestrian Light | Blue | 220Ω |
| O24 | %QX0.5 | D2_TL_Green | D2 TL - Green | Green | 220Ω |
| O26 | %QX0.6 | D2_TL_Yellow | D2 TL - Yellow | Yellow | 220Ω |
| O32 | %QX0.7 | D2_TL_Red | D2 TL - Red | Red | 220Ω |
| O36 | %QX1.0 | D2_RL | D2 Road Light | White | 100Ω |

Inputs: I3 = D2-PB (Pedestrian Red), I5 = D2-PB (Pedestrian Blue)

---

## 9. Security Assessment

### 9.1 Vulnerability Register

| # | Vulnerability | Severity | CVSS Est. | MITRE ATT&CK ICS | IEC 62443 |
|---|--------------|----------|-----------|-------------------|-----------|
| 1 | Default credentials (`openplc/openplc`) | **Critical** | 9.8 | T0886 Valid Accounts | FR 1.1, CR 1.1 |
| 2 | Unauthenticated Modbus TCP (R/W) | **High** | 8.6 | T0859 Valid Accounts, T0807 Command Line Interface | CR 1.2, CR 5.1 |
| 3 | Unauthenticated DNP3 | **High** | 8.2 | T0859, T0806 Exploitation of Remote Services | CR 1.2 |
| 4 | Unauthenticated EtherNet/IP | **High** | 8.2 | T0859, T0806 | CR 1.2 |
| 5 | No HTTPS (plaintext HTTP) | **Medium** | 5.3 | T0886, T1040 Network Sniffing | CR 4.1 |
| 6 | pigpiod exposed (direct GPIO) | **High** | 7.5 | T0812 Mirror Screen, T0859 | CR 1.2, CR 7.1 |
| 7 | SQL Injection on `/reload-program` | **High** | 8.6 | T0819 Valid Accounts, T1190 Exploit Public Application | CR 1.1, CR 7.6 |
| 8 | No .st file download protection | **Low** | 3.7 | T0865 Data exfiltration (via SQLi) | CR 3.1 |
| 9 | Single user account (no RBAC) | **Medium** | 6.5 | T0886 Valid Accounts | CR 1.1, FR 1.2 |
| 10 | Persistent Storage disabled | **Low** | 2.7 | T0865 (no forensic data) | CR 6.2 |

### 9.2 Attack Surface Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                 OpenPLC Webserver (:8080)                      │
│        Default creds: openplc/openplc                          │
│        SQLi: /reload-program?table_id=                         │
│        No HTTPS (plaintext HTTP)                               │
├───────────┬───────────┬───────────┬──────────────────────────┤
│  Modbus   │   DNP3    │ EtherNet/IP│       pigpiod            │
│  (:502)   │ (:20000)  │ (:44818)   │      (:8888)             │
│  No auth  │  No auth  │  No auth   │   No auth                │
│  R/W coils│  SCADA    │  CIP r/w   │   Direct GPIO control    │
│  FC 01-04 │  commands │  commands  │   Bypasses PLC logic      │
├───────────┴───────────┴───────────┴──────────────────────────┤
│            Raspberry Pi Hardware (Linux 5.14+)                 │
│     GPIO → LEDs, Buttons, Traffic Lights, Buildings            │
│     No firewall, no IDS, no segmentation                       │
└──────────────────────────────────────────────────────────────┘
         ↑ Directly reachable from any network position ↑
```

### 9.3 Attack Scenarios (Workshop Context)

| Scenario | Attack Path | Physical Impact | Real-World Equivalent |
|----------|------------|-----------------|----------------------|
| **Traffic collision** | Modbus write coils: set D1_TL_Green=1, D1_TL_Red=1 simultaneously | Both green + red ON → driver confusion → collision | Michigan traffic light hack (2013) |
| **Grid failure simulation** | Modbus write: set all ET_Red=1, ET_Green=0 | All towers show RED → simulated power outage | Ukraine power grid (2015, 2022) |
| **PLC shutdown** | HTTP POST to /stop_plc with default creds | PLC stops executing → all lights freeze | Colonial Pipeline shutdown (2021) |
| **Malicious program upload** | HTTP POST to /upload_program with crafted .st file | Attacker controls all village I/O logic | Stuxnet (2010) |
| **GPIO bypass** | pigpiod write to pin directly | Bypass PLC safety interlocks entirely | Trisis/Triton SIS attack (2017) |
| **Source code theft** | Blind SQLi on reload-program?table_id | Extract PLC program logic (38774.st) | Intellectual property theft |
| **SIS bypass** | Modbus write to discrete input registers | Override safety button state | Safety interlock bypass |

---

## 10. Remediation Recommendations

### 10.0 OT Security Journey — 5 Use Cases (Fortinet Framework)

The Fortinet white paper outlines 5 use cases for OT security transformation. The village should progress through these incrementally:

| Use Case | Focus | Village Priority | Key Actions |
|----------|-------|-----------------|-------------|
| **1. WAN Security** | Remote access, VPN, MFA | High | Add firewall at network edge; require MFA for web access; secure remote maintenance |
| **2. LAN Security** | Segmentation, NAC, visibility | **Critical** | Segment PLCs into VLANs; add asset discovery; implement network access control |
| **3. Advanced Threat Protection** | IPS, virtual patching, anti-malware | Medium | Deploy IDS with OT signatures (Modbus/DNP3 rules); virtual patching for legacy devices |
| **4. SOC/Operations** | SIEM, SOAR, incident response | Long-term | Centralized logging; OT-specific incident response playbook; automated alerting |
| **5. Third-party Integration** | Partner solutions, APIs | Future | Integrate with OT security vendors (Claroty, Nozomi, Dragos) for deeper visibility |

**Customer Success Stories (from Fortinet white paper):**
- **Herzog Technologies (Railway)** — Secured IT/OT for freight + passenger rail using FortiGate NGFWs; centralized threat detection across distributed network
- **California Water District** — Improved OT security with FortiGate + FortiSwitch; increased safety of area residents
- **Toyota Material Handling** — Eliminated east-west lateral movement with FortiGate NGFWs + FortiDeceptor deception

### 10.1 Immediate (Critical)

| # | Action | Addresses | IEC 62443 |
|---|--------|-----------|-----------|
| 1 | Change default credentials | Vuln #1 | CR 1.1 |
| 2 | Add firewall rules to restrict port 502/20000/44818 to authorized IPs only | Vuln #2-4 | CR 5.1 |
| 3 | Disable pigpiod (port 8888) when not needed for configuration | Vuln #6 | CR 7.1 |
| 4 | Patch SQL injection on reload-program endpoint | Vuln #7 | CR 7.6 |

### 10.2 Short-term (High)

| # | Action | Addresses | IEC 62443 |
|---|--------|-----------|-----------|
| 5 | Enable HTTPS with self-signed certificate | Vuln #5 | CR 4.1 |
| 6 | Implement network segmentation (VLAN/firewall between PLCs and user network) | Purdue Model | CR 5.1 |
| 7 | Add Modbus TCP gateway/proxy with authentication | Vuln #2 | CR 1.2 |
| 8 | Create additional user accounts with role-based access | Vuln #9 | FR 1.2 |

### 10.3 Long-term (Medium/Low)

| # | Action | Addresses | IEC 62443 |
|---|--------|-----------|-----------|
| 9 | Enable Persistent Storage for audit logging | Vuln #10 | CR 6.2 |
| 10 | Deploy OT IDS (e.g., Suricata with ICS rules) for Modbus/DNP3 anomaly detection | Visibility | CR 6.1 |
| 11 | Implement patch management process for Raspberry Pi OS | "Not evolving" threat | CR 2.1 |
| 12 | Regular backup of .st program files and OpenPLC configuration | Resilience | CR 7.3 |

---

## 11. Third Device: 192.168.202.241

| Property | Value |
|----------|-------|
| Status | Up (responds to ARP ping, 0% loss) |
| MAC | BA:3D:33:3A:B2:FD (Unknown vendor) |
| Open TCP Ports | None (all 65,535 closed) |
| OS | Unknown (too many fingerprint matches) |
| Likely Role | Network switch, I/O module, or UDP-only device |

> This device was labeled "K" in the workshop whiteboard notes alongside "O" (Orange) and "P" (Purple).

---

## 12. Tools & Scripts Used

| Tool | File | Purpose |
|------|------|---------|
| Nmap | `nmap/*.xml` | Full TCP port scan with service/OS detection |
| pymodbus | `mbtget_read.py` | Modbus TCP register reader (mbtget-style) |
| Playwright | `dump_webserver.py` | Full OpenPLC webserver page screenshot dump |
| Python requests | `probe_download*.py`, `extract_st*.py` | HTTP API probing and .st file extraction attempts |
| SQL injection | `sqli_extract_st.py` | Blind SQLi on reload-program endpoint |

---

## 13. References

- [Fortinet OT Security White Paper](https://www.fortinet.com/content/dam/fortinet/assets/white-papers/wp-solution-guide-to-ot-cybersecurity.pdf) — *A Solution Guide to Operational Technology Cybersecurity* (Aug 2025, MKTG-1597)
- [ICS TKO Village Lab](https://github.com/0x4a756a75/ics-security/blob/main/lab/ics-tko-village.md)
- [ENISA 2024 Report — State of Cybersecurity in the Union](https://www.enisa.europa.eu/)
- IEC 62443 / ISA 62443 — Industrial Automation Security (7 Foundational Requirements)
- TS 50701 — Railway Cybersecurity Engineering
- NIST SP 800-82 Rev.3 — Guide to ICS Security
- NERC-CIP — North American Electric Reliability Corporation CIP standards
- NIS2 Directive — EU network and information systems security
- IACS UR E26/E27 — Maritime cyber resilience (ships built after Jan 2024)
- O-PAS — Open Process Automation Standard (requires IEC 62443-4-2 SL2 minimum)
- MITRE ATT&CK for ICS — [attack.mitre.org/matrices/ics](https://attack.mitre.org/matrices/ics/)
- SANS ICS 5 Critical Controls — Defensible Architecture, Visibility, Remote Access, Vulnerability Mgmt, IR
- Tinkercad — [tinkercad.com](https://www.tinkercad.com) (breadboard simulation)

### 13.1 Forward-Looking Trends (Fortinet White Paper)

| Trend | Impact on OT Security | Village Relevance |
|-------|----------------------|-------------------|
| **Containerization** | OT will adopt containers for IIoT deployment; new attack surface for host OS, images, and runtime | OpenPLC already runs as a Python process; future containerization would add new risks |
| **GenAI** | AI for threat detection, predictive maintenance, process optimization; but also AI-enabled attacks | AI could be used to detect Modbus anomalies; also risk of AI-generated PLC malware |
| **Workforce Development** | 52.6% of OT security workforce has ≤5 years experience; specialized ICS/OT knowledge is scarce | Workshop participants are building this expertise — the village is a training ground |
| **5G Connectivity** | 5G as industrial LAN for factory robotics; also failover for OT sites | Not applicable to village but relevant for real railway/transport deployments |
| **Cloud Adoption** | 26% of orgs now leverage cloud for ICS/OT applications (15% increase YoY) | OpenPLC could be cloud-managed in future, increasing attack surface |

### 13.2 Reference Architectures

| Architecture | Description | Village Mapping |
|-------------|-------------|-----------------|
| **PERA (Purdue Model)** | Clear hierarchy for network segmentation (Levels 0-4 + DMZ at 3.5) | Village has no levels — everything at Level 1, directly reachable |
| **O-PAS** | Open, interoperable, secure architecture; requires SL2 minimum | Village fails SL2 (no identification, no use control) |
| **IIRA** | Industrial Internet Reference Architecture for IIoT systems | Not applicable — village uses no IIoT/cloud connectivity |
