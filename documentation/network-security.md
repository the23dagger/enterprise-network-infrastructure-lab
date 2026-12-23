# Network security

Configuration: [acl-config.txt](../configurations/acl-config.txt) and
[nat-config.txt](../configurations/nat-config.txt)

## Policy

| From \ To | Mgmt | HR | Finance | IT | Servers | Network devices | Internet |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Management | - | No | No | No | Services | No | Yes |
| HR | No | - | **No** | No | Services | No | Yes |
| Finance | No | No | - | No | Services | No | Yes |
| IT | Support | Support | **No** | - | Services | SSH, ping | Yes |
| IT-PC1, IT-PC2 | Yes | Yes | **Yes** | - | Yes | Yes | Yes |
| Servers | No | No | No | No | - | No | No |
| Internet | No | No | No | No | No | No | - |

- **Services:** DNS on SRV-DNS, HTTP and HTTPS on SRV-WEB, and ping.
- **Support:** ping and remote desktop (TCP 3389).

## How the access lists work

Each network has one extended list, applied **inbound** on its subinterface. Unwanted
packets are dropped where they enter R1, before routing.

A list is read from top to bottom and the first match wins. If nothing matches, the packet
is dropped. The order in every department list is therefore:

1. Allow DHCP and the needed services.
2. Allow replies to IT.
3. Deny everything else in 192.168.0.0/16.
4. Allow the rest, which can only be the internet.

If rule 4 came before rule 3, every department would reach every other one.

## Replies need rules too

These lists have no memory of connections. When IT pings HR, the answer enters R1 from the
HR side and is checked by `HR_IN`. Without this line the ping fails, although `IT_IN`
allows it:

```plaintext
permit icmp 192.168.20.0 0.0.0.255 192.168.40.0 0.0.0.255 echo-reply
```

For TCP, `established` allows only packets with the ACK or RST flag. A new connection
starts with a plain SYN and is dropped.

In the Finance list, replies are allowed only to 192.168.40.5 and 192.168.40.6.

## Device access

- SSH version 2 only, no Telnet.
- `access-class 10` accepts logins from the IT network only.
- Sessions close after 10 idle minutes.
- The password in the files is the placeholder `__LAB_SECRET__`. Use a password that you
  use nowhere else, because the `.pkt` file contains its hash.

## NAT/PAT

All departments share the address 203.0.113.2. R1 tells the connections apart by port
number, which is why it is called PAT or `overload`. Servers and network devices are not
in the NAT list, so they have no internet access.

`OUTSIDE_IN` accepts only replies from the internet. NAT hides addresses, but it is not a
firewall, so the filter is a separate list.

## Check

```plaintext
show access-lists
show ip nat translations
```

`show access-lists` counts the matches of each rule. After a blocked ping from HR to
Finance, the counter of the Finance rule in `HR_IN` must go up.

## Known limits

- The two administrator PCs are recognized by address only. Another IT user could set
  192.168.40.5 on their own PC while IT-PC1 is off. A real network would use 802.1X, or
  DHCP snooping with IP source guard.
- `established` checks a flag, not the connection. A stateful firewall is stronger.
- Access lists do not filter traffic inside one VLAN.
- R1, SW1 and the ISP link have no backup. If one fails, the network is down.
