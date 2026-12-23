# DHCP and DNS

## DHCP

Configuration: [dhcp-config.txt](../configurations/dhcp-config.txt)

R1 has one pool per department. It knows which pool to use from the subinterface where the
request arrives. Each client receives an address, the gateway and the DNS server.

`ip dhcp excluded-address` keeps .1 to .20 free in every network, for the gateway and
fixed addresses. The first client gets .21. Servers and network devices never use DHCP:
their addresses must not change, because access lists and DNS records depend on them.

```plaintext
show ip dhcp binding
show ip dhcp pool
```

On a PC: `ipconfig /renew`, then `ipconfig /all`. An address starting with 169.254 means
that no DHCP answer arrived.

## DNS

SRV-DNS is set up in its window: **Services > DNS**, service **On**, then add:

| Name | Type | Address |
| --- | --- | --- |
| intranet.techcorp.internal | A | 192.168.50.20 |
| www.example.com | A | 198.51.100.10 |

The top-level domain `.internal` is reserved for private networks, so the name can never
collide with a public one.

On SRV-WEB and INET-WEB, open **Services > HTTP** and check that HTTP and HTTPS are on.
Edit `index.html` on both, so it is clear which site answers.

On a PC:

```plaintext
nslookup intranet.techcorp.internal
```
