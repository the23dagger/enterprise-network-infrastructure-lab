# Troubleshooting

## Method

Work from the cable upwards and stop at the first step that fails.

| Step | Question | Command | Typical cause |
| --- | --- | --- | --- |
| 1 | Is the link up? | `show ip interface brief` | Port is shut down, wrong cable |
| 2 | Is the port in the right VLAN? | `show vlan brief` | Wrong access VLAN |
| 3 | Does the trunk carry the VLAN? | `show interfaces trunk` | VLAN missing from the allowed list |
| 4 | Does the PC have a correct address? | `ipconfig /all` | DHCP failed (169.254.x.x) |
| 5 | Does the gateway answer? | `ping 192.168.x.1` | Wrong tag on the subinterface |
| 6 | Is there a route? | `show ip route` | Default route missing |
| 7 | Does an access list block it? | `show access-lists` | Rule missing or in the wrong order |
| 8 | Is the address translated? | `show ip nat translations` | Network missing from access list 1 |
| 9 | Does the name resolve? | `nslookup` | DNS service off or record missing |

If an address works and the name does not, the problem is DNS, not the network.

## Fault drills

Save the file first. Break one thing, look at the symptom, find the cause with the table
above, then repair it. The symptoms are what the design predicts.

| # | Break it | Expected symptom | Repair |
| --- | --- | --- | --- |
| 1 | SW2 Gi0/1: `switchport trunk allowed vlan 40,99` | Finance loses everything, IT still works | `switchport trunk allowed vlan 30,40,99` |
| 2 | SW1 Fa0/4: `switchport access vlan 10` | HR-PC1 gets a 192.168.10.x address after renewing | `switchport access vlan 20` |
| 3 | R1: `no ip route 0.0.0.0 0.0.0.0 203.0.113.1` | Intranet works, internet does not | Add the route again |
| 4 | R1 Gi0/0.20: `no ip nat inside` | Only HR loses the internet | `ip nat inside` |
| 5 | R1 `HR_IN`: `no permit icmp 192.168.20.0 0.0.0.255 192.168.40.0 0.0.0.255 echo-reply` | IT cannot ping HR, although `IT_IN` allows it | Rebuild the list in the right order |
| 6 | SRV-DNS: turn the DNS service off | Websites open by address, not by name | Turn it on |

In drill 5, a rule that is added again goes to the end of the list, after the deny rule,
and has no effect. Remove the list with `no ip access-list extended HR_IN` and paste the
whole block from [acl-config.txt](../configurations/acl-config.txt).
