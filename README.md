# Enterprise Network Infrastructure & Security Lab

A Cisco Packet Tracer project that designs, configures and secures the network of a small
company: VLANs, inter-VLAN routing, DHCP, DNS, access lists and NAT/PAT.

![Network diagram](topology/network-diagram.png)

> **Status:** the configurations pass the offline check. The Packet Tracer tests are not
> recorded yet.

## Project overview

TECHCORP has 20 employees in Management, HR, Finance and IT. Each department gets its own
network. All of them can use the company services and the internet, but not each other's
computers. Finance is open to two authorized IT administrators only.

## What is configured

| Area | Result |
| --- | --- |
| [Addressing](documentation/ip-addressing.md) | One /24 per VLAN, a /30 for the WAN link |
| [VLANs](documentation/vlan-configuration.md) | Four departments, servers and device management on two switches |
| [Routing](documentation/routing.md) | Router-on-a-stick and a static default route |
| [DHCP and DNS](documentation/dhcp-dns.md) | Four address pools, internal names |
| [Security](documentation/network-security.md) | Seven access lists, SSH from IT only, port security, unused ports off |
| [NAT/PAT](documentation/network-security.md#natpat) | One public address for all departments |

The reasons behind the design are in [network-design.md](documentation/network-design.md).

## Build it

You need Cisco Packet Tracer, free with a [Networking Academy](https://www.netacad.com/)
account.

**By hand.** Place and cable the devices as in the
[design](documentation/network-design.md), then paste the files in this order. Each block
names its device. Replace `__LAB_SECRET__` with your own lab password.

| Stage | File | Devices |
| --- | --- | --- |
| 1 | [switch-config.txt](configurations/switch-config.txt) | SW1, SW2 |
| 2 | [vlan-config.txt](configurations/vlan-config.txt) | SW1, SW2 |
| 3 | [router-config.txt](configurations/router-config.txt) | R1, ISP |
| 4 | [dhcp-config.txt](configurations/dhcp-config.txt) | R1 |
| 5 | [acl-config.txt](configurations/acl-config.txt) | R1 |
| 6 | [nat-config.txt](configurations/nat-config.txt) | R1 |

**With a script.** The [PTBuilder](https://github.com/kimmknight/PTBuilder) extension can
place, cable and configure everything:

1. Paste [1-build-network.js](topology/1-build-network.js) into the Builder Code Editor,
   set `LAB_SECRET` on the first line and run it.
2. When all links are green, run [2-start-clients.js](topology/2-start-clients.js).

Both ways end with the [DNS and web server settings](documentation/dhcp-dns.md#dns).

## Testing

**Offline check.** A Python script reads the configuration files, sends sample traffic
through a model of R1, including the replies, and compares the result with the security
policy. It needs no Cisco software and no extra packages.

```bash
python tests/verify_configs.py
```

Result: 119 of 119 passed, see [config-check.txt](tests/results/config-check.txt). The
check proves that the rules match the policy. It does not prove that a device accepts
every command.

**Packet Tracer.** 18 tests on the running network, including connections that must fail:
[packet-tracer-tests.md](tests/packet-tracer-tests.md).

After changing a configuration file, run `python tools/build_topology.py` to update the
build scripts.

## Troubleshooting

A step-by-step method and six fault drills:
[troubleshooting.md](documentation/troubleshooting.md)

## Known limits

This is a simulation. There is no redundancy, administrator PCs are recognized by address
only, and access lists are not a stateful firewall. Details are in
[network-security.md](documentation/network-security.md#known-limits).

## License

[MIT](LICENSE)
