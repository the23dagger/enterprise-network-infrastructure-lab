# VLAN configuration

Configuration: [switch-config.txt](../configurations/switch-config.txt) and
[vlan-config.txt](../configurations/vlan-config.txt)

A VLAN splits one switch into several separate networks. Devices in different VLANs can
only talk through R1, and that is where the access lists are.

## Port assignment

| Switch | Ports | VLAN | Devices |
| --- | --- | --- | --- |
| SW1 | Fa0/1-3 | 10 | MGMT-PC1 to 3 |
| SW1 | Fa0/4-7 | 20 | HR-PC1 to 4 |
| SW1 | Fa0/21-22 | 50 | SRV-DNS, SRV-WEB |
| SW1 | Fa0/8-20, 23-24 | 999 | Unused, shut down |
| SW2 | Fa0/1-5 | 30 | FIN-PC1 to 5 |
| SW2 | Fa0/6-13 | 40 | IT-PC1 to 8 |
| SW2 | Fa0/14-24, Gi0/2 | 999 | Unused, shut down |

## Trunks

| Link | Allowed VLANs | Native VLAN |
| --- | --- | --- |
| SW1 Gi0/1 - R1 Gi0/0 | 10, 20, 30, 40, 50, 99 | 999 |
| SW1 Gi0/2 - SW2 Gi0/1 | 30, 40, 99 | 999 |

An access port belongs to one VLAN and sends normal frames. A trunk carries several VLANs
and adds an 802.1Q tag with the VLAN number to each frame.

- Only VLANs that are needed on the other side are allowed on a trunk.
- The native VLAN is the one sent without a tag. It is an unused VLAN, so untagged frames
  lead nowhere.
- `switchport nonegotiate` stops a PC from negotiating a trunk with the switch.

## Port protection

| Setting | Effect |
| --- | --- |
| `port-security maximum 1`, `sticky` | The port learns the first device and drops all others |
| `violation restrict` | Drops and counts wrong devices without shutting the port |
| `spanning-tree portfast` | The PC gets a link at once, so DHCP does not time out |
| `spanning-tree bpduguard enable` | Shuts the port if someone connects a switch |

## Check

```plaintext
show vlan brief
show interfaces trunk
show port-security interface FastEthernet0/1
```
