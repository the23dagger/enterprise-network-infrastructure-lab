# IP addressing

## Networks

| VLAN | Name | Network | Gateway (R1) | Assignment |
| --- | --- | --- | --- | --- |
| 10 | Management | 192.168.10.0/24 | 192.168.10.1 | DHCP from .21 |
| 20 | HR | 192.168.20.0/24 | 192.168.20.1 | DHCP from .21 |
| 30 | Finance | 192.168.30.0/24 | 192.168.30.1 | DHCP from .21 |
| 40 | IT | 192.168.40.0/24 | 192.168.40.1 | DHCP from .21, two fixed |
| 50 | Servers | 192.168.50.0/24 | 192.168.50.1 | Fixed |
| 99 | Network devices | 192.168.99.0/24 | 192.168.99.1 | Fixed |
| - | WAN | 203.0.113.0/30 | 203.0.113.1 (ISP) | Fixed |
| - | Internet server | 198.51.100.0/24 | 198.51.100.1 (ISP) | Fixed |

The third number of every internal address is the VLAN number, so an address in a log
shows its department at once. 203.0.113.0/24 and 198.51.100.0/24 are reserved for
documentation (RFC 5737) and belong to nobody.

## Fixed addresses

| Device | Address |
| --- | --- |
| IT-PC1, IT-PC2 (authorized administrators) | 192.168.40.5, 192.168.40.6 |
| SRV-DNS | 192.168.50.10 |
| SRV-WEB | 192.168.50.20 |
| SW1, SW2 | 192.168.99.2, 192.168.99.3 |
| R1 on the WAN | 203.0.113.2 |
| INET-WEB | 198.51.100.10 |

## Subnetting

A /24 leaves 8 bits for hosts: 2^8 - 2 = 254 usable addresses. That is far more than a
department needs, but private addresses are free and readable networks prevent mistakes.

The WAN link has exactly two devices, so it uses a /30: 2^2 - 2 = 2 usable addresses.
Public addresses are scarce, so nothing is wasted there.

If all departments had to share one /24, variable-length subnets would fit them, largest
first. Each network needs one address per PC plus one for the gateway.

| Department | Needed | Subnet | Usable range | Broadcast |
| --- | --- | --- | --- | --- |
| IT | 9 | 192.168.10.0/28 | .1 - .14 | .15 |
| Finance | 6 | 192.168.10.16/29 | .17 - .22 | .23 |
| HR | 5 | 192.168.10.24/29 | .25 - .30 | .31 |
| Management | 4 | 192.168.10.32/29 | .33 - .38 | .39 |

Finance would be full on the first day. This is why the lab uses /24 networks.
