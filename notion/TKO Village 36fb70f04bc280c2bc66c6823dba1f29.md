# TKO Village

IT OT ICS SCADA DCS PLC

![IMG_8519.jpeg](IMG_8519.jpeg)

PLC = 電腦，構造相似

PLC connected to sensor

how to program  PLC

e.g. 工業流水線入水

Air gap

以前嘅 IT 同 OT 係 air gap，部分嘅野先可以 monitor by IT network, e.g. for KPI

![IMG_8520.jpeg](IMG_8520.jpeg)

![IMG_8521.jpeg](IMG_8521.jpeg)

OT 要追求 High Availability, 通常唔 reboot, 一用就 10 years+
係個 parameter 幫佢做 protection

OT: From CIA → S(afety)CIA, 唔做 encryption, 保證 integrity 

Possible to sniff from network directly

Operation safe > system saft

OT modem → 同一唔同 vendor 嘅 protocol

OT System → isolated, 所以有 remote access 方便 main, but attack surface

e.g. MTR 啲 system 係 underground, SAMS (physically protected) 要先 report 再拍卡先可以入

IT 容易有 script kiddies，OT 要花時間打

OT likely 已經被入侵 just 等時間 shutdown (APT like)

Hard to 打 OT directly, 所以 IT → OT 係大多數途徑

reason of OT incident 其一之被炒員工 timebomb

![IMG_8522.jpeg](IMG_8522.jpeg)

![IMG_8523.jpeg](IMG_8523.jpeg)

[https://www.fortinet.com/content/dam/fortinet/assets/white-papers/wp-solution-guide-to-ot-cybersecurity.pdf](https://www.fortinet.com/content/dam/fortinet/assets/white-papers/wp-solution-guide-to-ot-cybersecurity.pdf)

Bank and elecricity 有 regulation 所以 maturity 大

![IMG_8524.jpeg](IMG_8524.jpeg)

Europe → PLC need cyber security

萬一 production line 出事無人孭飛，who will be responsible? (蜘蛛俠 meme)

![IMG_8525.jpeg](IMG_8525.jpeg)

TS 50701

Ops (OCC in 青衣)

每條線都有 track system, cross track 嘅 communication

Power system (同 track system 分開)

![IMG_8526.jpeg](IMG_8526.jpeg)

Passenger info CCTV 嗰啲又分開

APG (platform gate), platform screen door

到站開門 → inter locking system

- reset (?
- 檢查到站
- 開門

每個 component 都可以係唔同 supplier 

need interface plan for client

Example:

Smart toilet connected to cloud

Staff mobile → 睇到 toilet status → 睇下有無人 lock in toilet (出過事先有神奇 requirement)

Track → point machine → for change direction of train

都有 inter locking 的，not really pure machincal

ISA 62443

![IMG_8527.jpeg](IMG_8527.jpeg)

RTU (remote terminal unit) → connected to SCADA

Green field 容易過做 Brown Field (已經有 system)

可以做 segmentation 做 control

OT 比 IT 更怕 downtime → pentest agreement

most of the time is White (over grey)

Brown Field 驚 downtime，得兩個鐘頭收車時間做

所以 whitebox 會減少 down time

![IMG_8528.jpeg](IMG_8528.jpeg)

Passive scan 

patch management in OT is sensitive

over 5V → 燒

```jsx
voltage control <--> modem <--> R pi *2
```

DIN plate

![IMG_8530.jpeg](IMG_8530.jpeg)

![IMG_8531.jpeg](IMG_8531.jpeg)

![IMG_8532.jpeg](IMG_8532.jpeg)

![IMG_8534.jpeg](IMG_8534.jpeg)

siemens PLC

![IMG_8533.jpeg](IMG_8533.jpeg)

voltage unit

[https://github.com/0x4a756a75/ics-security](https://github.com/0x4a756a75/ics-security)

![image.png](image.png)

Simulate real PLC

[tinkercad.com](http://tinkercad.com) free Autodesk for breadboard simulation

need to guess of this is blackbox, compare with github setup

![IMG_8545.jpeg](IMG_8545.jpeg)

![IMG_8539.jpeg](IMG_8539.jpeg)

![IMG_8543.jpeg](IMG_8543.jpeg)