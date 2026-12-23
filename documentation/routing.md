# Routing

Configuration: [router-config.txt](../configurations/router-config.txt)

## Inter-VLAN routing

R1 has one cable to SW1 and one logical subinterface per VLAN:

```plaintext
interface GigabitEthernet0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
```

`encapsulation dot1Q 20` connects the subinterface to VLAN 20. Its address is the default
gateway of every HR PC. The physical port has no address, but needs `no shutdown`:
while it is down, all subinterfaces are down.

## Path of a packet

IT-PC1 (192.168.40.5) pings FIN-PC1 (192.168.30.21):

1. The target is in another network, so the PC sends the packet to its gateway, 192.168.40.1.
2. SW2 tags the frame with VLAN 40. It crosses SW1 to R1.
3. R1 checks the access list `IT_IN`, then finds 192.168.30.0/24 in its routing table.
4. R1 sends the packet back down the same cable, now tagged with VLAN 30.
5. The reply takes the same way back and is checked by `FINANCE_IN`.

## Static default route

```plaintext
ip route 0.0.0.0 0.0.0.0 203.0.113.1
```

R1 knows its connected networks. Everything else goes to the ISP.

## Check

```plaintext
show ip interface brief
show ip route
```

`show ip route` should list six networks behind Gi0/0, the WAN network behind Gi0/1 and
one `S*` default route.
