# Packet Tracer tests

Run these on the finished network and replace "Not run" with the real result. The first
ping between two devices often loses one packet while ARP finds the address. Repeat it.

| # | Area | From | Test | Expected | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | VLAN | SW1, SW2 | `show vlan brief` | Ports as in the VLAN table | Not run |
| 2 | Trunk | SW1 | `show interfaces trunk` | Two trunks, native VLAN 999 | Not run |
| 3 | Routing | R1 | `show ip route` | Six VLANs, WAN, default route | Not run |
| 4 | DHCP | HR-PC1 | `ipconfig /all` | 192.168.20.21 or higher | Not run |
| 5 | DHCP | R1 | `show ip dhcp binding` | 18 leases | Not run |
| 6 | DNS | HR-PC1 | `nslookup intranet.techcorp.internal` | 192.168.50.20 | Not run |
| 7 | Web | HR-PC1 | Browser: `http://intranet.techcorp.internal` | Intranet page | Not run |
| 8 | NAT | HR-PC1 | Browser: `http://www.example.com` | Internet page | Not run |
| 9 | NAT | R1 | `show ip nat translations` right after test 8 | Entry with 203.0.113.2 | Not run |
| 10 | Path | HR-PC1 | `tracert 198.51.100.10` | 192.168.20.1, 203.0.113.1, target | Not run |
| 11 | ACL | HR-PC1 | Ping FIN-PC1 | **Blocked** | Not run |
| 12 | ACL | R1 | `show access-lists HR_IN` after test 11 | Finance rule has matches | Not run |
| 13 | ACL | IT-PC1 | Ping FIN-PC1 | Works | Not run |
| 14 | ACL | IT-PC3 | Ping FIN-PC1 | **Blocked** | Not run |
| 15 | ACL | IT-PC3 | Ping HR-PC1 | Works | Not run |
| 16 | SSH | IT-PC3 | `ssh -l netadmin 192.168.99.2` | Login works | Not run |
| 17 | SSH | HR-PC1 | `ssh -l netadmin 192.168.99.2` | **Blocked** | Not run |
| 18 | WAN | INET-WEB | Ping 203.0.113.2 | **Blocked** | Not run |

A device counts as tested only if the "blocked" tests fail for the right reason. Test 12
proves that the access list dropped the ping, and not a broken cable.
