# Network design

## Requirements

TECHCORP has 20 employees in four departments. The network must:

- separate the departments from each other,
- give every department DNS, the intranet website and internet access,
- keep Finance closed to everyone except two IT administrators,
- let the IT department manage routers and switches, and nobody else.

![Network diagram](../topology/network-diagram.png)

## Devices

| Device | Model | Role |
| --- | --- | --- |
| R1 | 2911 | Routing between VLANs, DHCP, access lists, PAT |
| SW1 | 2960-24TT | Core switch: Management, HR, servers |
| SW2 | 2960-24TT | Access switch: Finance, IT |
| ISP | 2911 | Simulates the internet provider |
| SRV-DNS, SRV-WEB | Server-PT | DNS and the intranet website |
| INET-WEB | Server-PT | A website on the internet |

## Cabling

| From | To | Cable |
| --- | --- | --- |
| R1 Gi0/1 | ISP Gi0/0 | Crossover |
| ISP Gi0/1 | INET-WEB | Crossover |
| R1 Gi0/0 | SW1 Gi0/1 | Straight-through |
| SW1 Gi0/2 | SW2 Gi0/1 | Crossover |
| PCs and servers | Switch ports, see [VLAN configuration](vlan-configuration.md) | Straight-through |

## Decisions

**Two switches instead of one.** One 24-port switch has room for 20 PCs and two servers,
but not for growth. The second switch also makes a real switch-to-switch trunk necessary.

**Router-on-a-stick.** One router port carries all VLANs. This is cheap and enough for 20
people, and all traffic between departments passes one place where it can be filtered. The
cost is a shared 1 Gbit/s link. A larger company would route on a layer 3 switch.

**DHCP on R1, not on a server.** The configuration stays in one text file and needs no
relay. With a DHCP server in VLAN 50, each department interface would need
`ip helper-address 192.168.50.x` and the access lists would have to allow the relayed traffic.

**The ISP router has no route to 192.168.0.0/16.** On the real internet nobody has one
either. If NAT is wrong, internet access fails visibly instead of working by accident.
