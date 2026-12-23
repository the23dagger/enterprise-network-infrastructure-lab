"""Offline check of the TECHCORP configurations. Needs only Python 3.8+.

It reads the files in configurations/ and checks addressing, VLANs, trunks, DHCP
and NAT. Then it sends sample traffic through a small model of R1, including the
reply, and compares the result with the security policy written below.

It is not a Cisco emulator. It proves that the rules say what the policy asks for,
not that a device accepts every command. That is tested in Packet Tracer.
"""
import ipaddress as ip
import re
import sys
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build_topology
import labconfig as lab

WAN_IP, INTERNET = "203.0.113.2", "198.51.100.10"
WAN = "GigabitEthernet0/1"
Packet = namedtuple("Packet", "proto src sport dst dport kind")
failed = passed = 0


def check(name, ok, detail=""):
    global failed, passed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))


# ---------- reading the configuration ----------
def interfaces(commands):
    """{interface: [lines]}; the same interface may appear in several stages."""
    result, current = {}, None
    for line in commands:
        if line.startswith("interface "):
            current = result.setdefault(line.split(" ", 1)[1], [])
        elif line == "exit":
            current = None
        elif current is not None:
            current.append(line)
    return result


def value(lines, prefix):
    return next((l[len(prefix):].strip() for l in lines if l.startswith(prefix)), None)


def vlan_set(text):
    return {int(v) for v in text.split(",")} if text else set()


def read_acls(commands):
    acls, name = {}, None
    for line in commands:
        if line.startswith("ip access-list extended "):
            name = line.split()[-1]
            acls[name] = []
        elif line == "exit":
            name = None
        elif name and not line.startswith("remark"):
            acls[name].append(line)
    return acls


# ---------- access list model ----------
def take_address(words):
    first = words.pop(0)
    if first == "any":
        return 0, 0xFFFFFFFF
    if first == "host":
        return int(ip.ip_address(words.pop(0))), 0
    return int(ip.ip_address(first)), int(ip.ip_address(words.pop(0)))


def take_port(words):
    if words and words[0] == "eq":
        words.pop(0)
        return int(words.pop(0))
    return None


def rule_matches(rule, p):
    words = rule.split()[1:]
    proto = words.pop(0)
    src, sport = take_address(words), take_port(words)
    dst, dport = take_address(words), take_port(words)
    option = words.pop(0) if words else None
    if words:
        raise ValueError(f"Unknown words in rule: {rule}")
    if proto not in ("ip", p.proto):
        return False
    for (base, wildcard), address in ((src, p.src), (dst, p.dst)):
        if (int(ip.ip_address(address)) ^ base) & ~wildcard & 0xFFFFFFFF:
            return False
    if (sport not in (None, p.sport)) or (dport not in (None, p.dport)):
        return False
    return option in (None, p.kind)


def allowed(acl, p):
    for rule in acl:
        if rule_matches(rule, p):
            return rule.startswith("permit")
    return False  # implicit deny


cfg = lab.load()
r1 = interfaces(cfg["R1"])
acls = read_acls(cfg["R1"])
nets, acl_on, nat_inside = {}, {}, set()
for name, lines in r1.items():
    if address := value(lines, "ip address "):
        nets[name] = ip.ip_interface(address.replace(" ", "/"))
    acl_on[name] = value(lines, "ip access-group ")
    if "ip nat inside" in lines:
        nat_inside.add(name)


def standard_acl(number, address):
    for line in cfg["R1"]:
        if m := re.match(rf"access-list {number} permit (\S+) (\S+)$", line):
            base, wild = (int(ip.ip_address(x)) for x in m.groups())
            if not (int(ip.ip_address(address)) ^ base) & ~wild & 0xFFFFFFFF:
                return True
    return False


def port_of(address):
    """The R1 interface behind which an address lives."""
    return next((n for n, net in nets.items() if ip.ip_address(address) in net.network), WAN)


def enters(interface, p):
    name = acl_on[interface]
    return True if name is None else allowed(acls[name.split()[0]], p)


def trace(src, dst, proto, dport=None):
    """Return "allowed" (request and reply arrive), "blocked" (the request is
    dropped) or "one-way" (only the request arrives, which is always a mistake)."""
    kind = "echo" if proto == "icmp" else None
    came_in, goes_out = port_of(src), port_of(dst)
    if came_in == WAN and dst.startswith("192.168."):
        return "blocked"  # the ISP has no route to private addresses
    sport = None if proto == "icmp" else 50000
    if not enters(came_in, Packet(proto, src, sport, dst, dport, kind)):
        return "blocked"
    if dst in {str(n.ip) for n in nets.values()}:  # R1 itself
        return "allowed" if dport != 22 or standard_acl(10, src) else "blocked"
    # The switches filter SSH with their own access list 10.
    if dst.startswith("192.168.99.") and dport == 22 and not standard_acl(10, src):
        return "blocked"
    reply_to = src
    if goes_out == WAN:
        if came_in not in nat_inside or not standard_acl(1, src):
            return "one-way"  # not translated, so the internet cannot answer
        reply_to = WAN_IP
    kind = {"icmp": "echo-reply", "tcp": "established"}.get(proto)
    reply_ok = enters(goes_out, Packet(proto, dst, dport, reply_to, sport, kind))
    return "allowed" if reply_ok else "one-way"


# ---------- 1. addressing and VLANs ----------
print("== Addressing, VLANs and trunks ==")
values = list(nets.values())
check("R1 networks do not overlap", not any(
    a.network.overlaps(b.network) for i, a in enumerate(values) for b in values[i + 1:]))
for name, lines in r1.items():
    if "." in name:
        vlan = name.split(".")[1]
        check(f"{name}: tag and subnet match VLAN {vlan}",
              value(lines, "encapsulation dot1Q ") == vlan
              and str(nets[name].ip) == f"192.168.{vlan}.1")

sw = {n: interfaces(cfg[n]) for n in ("SW1", "SW2")}
vlans = {n: {int(l.split()[1]) for l in cfg[n] if re.match(r"vlan \d+$", l)} for n in sw}
for name, switch, port, vlan in [*lab.clients(), *((s[0], s[4], f"FastEthernet0/{s[5]}", s[6]) for s in lab.SERVERS)]:
    lines = sw[switch][port]
    check(f"{name}: {switch} {port} is an active access port in VLAN {vlan}",
          f"switchport access vlan {vlan}" in lines and "shutdown" not in lines
          and vlan in vlans[switch])


def trunk(switch, port):
    lines = sw[switch][port]
    return (vlan_set(value(lines, "switchport trunk allowed vlan ")),
            value(lines, "switchport trunk native vlan "), "switchport mode trunk" in lines)


check("SW1-SW2 trunk: same allowed and native VLAN on both ends",
      trunk("SW1", "GigabitEthernet0/2") == trunk("SW2", "GigabitEthernet0/1")
      and trunk("SW1", "GigabitEthernet0/2")[2])
check("SW1-R1 trunk carries exactly the VLANs that R1 routes",
      trunk("SW1", "GigabitEthernet0/1")[0] == {int(n.split(".")[1]) for n in r1 if "." in n})
for name in sw:
    allowed_here = set().union(*(vlan_set(value(l, "switchport trunk allowed vlan ")) for l in sw[name].values()))
    check(f"{name}: every VLAN allowed on a trunk exists", allowed_here <= vlans[name])
    used = {p for _, s, p, _ in lab.clients() if s == name} | {f"FastEthernet0/{s[5]}" for s in lab.SERVERS if s[4] == name}
    unused = [f"FastEthernet0/{n}" for n in range(1, 25) if f"FastEthernet0/{n}" not in used]
    check(f"{name}: all {len(unused)} unused FastEthernet ports are shut down",
          all("shutdown" in sw[name].get(p, []) for p in unused))

# ---------- 2. DHCP, NAT, references ----------
print("\n== DHCP, NAT and references ==")
pools, pool = {}, None
for line in cfg["R1"]:
    if line.startswith("ip dhcp pool "):
        pool = pools.setdefault(line.split()[-1], {})
    elif line == "exit":
        pool = None
    elif pool is not None:
        key, _, rest = line.partition(" ")
        pool[key] = rest
excluded = [tuple(map(ip.ip_address, l.split()[-2:])) for l in cfg["R1"] if l.startswith("ip dhcp excluded-address")]
check("There are four DHCP pools", len(pools) == 4)
for name, p in pools.items():
    net = ip.ip_network(p["network"].replace(" ", "/"))
    gateway = ip.ip_address(p["default-router"])
    check(f"Pool {name}: gateway is R1, DNS is SRV-DNS, gateway not leased",
          any(gateway == n.ip and net == n.network for n in values)
          and p["dns-server"] == lab.SERVERS[0][1]
          and any(a <= gateway <= b for a, b in excluded))
check("Fixed IT administrator addresses are outside the DHCP range", all(
    any(a <= ip.ip_address(v[0]) <= b for a, b in excluded) for v in lab.FIXED.values()))
used_acls = {v.split()[0] for v in acl_on.values() if v}
check("Every access list exists and is applied", used_acls == set(acls), used_acls ^ set(acls))
check("Every routed interface filters incoming traffic", all(acl_on[n] for n in nets))
check("PAT uses the WAN interface", "ip nat outside" in r1[WAN]
      and f"ip nat inside source list 1 interface {WAN} overload" in cfg["R1"])
for name, make in build_topology.OUTPUTS.items():
    path = lab.ROOT / "topology" / name
    check(f"topology/{name} matches the configurations",
          path.exists() and path.read_text(encoding="utf-8") == make())

# ---------- 3. security policy ----------
print("\n== Security policy (request and reply) ==")
MGMT, HR, FIN = "192.168.10.21", "192.168.20.21", "192.168.30.21"
ADMIN, ADMIN2, IT = "192.168.40.5", "192.168.40.6", "192.168.40.21"
DNS, WEB, SWITCH = "192.168.50.10", "192.168.50.20", "192.168.99.2"
PING, SSH, RDP, HTTP = ("icmp",), ("tcp", 22), ("tcp", 3389), ("tcp", 80)
HTTPS, DNSQ, SMB = ("tcp", 443), ("udp", 53), ("tcp", 445)
YES, NO = True, False
POLICY = [("DHCP request from " + n, None, None, i, YES) for n, i in
          (("Management", 10), ("HR", 20), ("Finance", 30), ("IT", 40))]
for n, a, gw in (("Management", MGMT, 10), ("HR", HR, 20), ("Finance", FIN, 30), ("IT", IT, 40)):
    POLICY += [
        (f"{n} -> own gateway ping", a, f"192.168.{gw}.1", PING, YES),
        (f"{n} -> DNS query", a, DNS, DNSQ, YES),
        (f"{n} -> intranet HTTP", a, WEB, HTTP, YES),
        (f"{n} -> intranet HTTPS", a, WEB, HTTPS, YES),
        (f"{n} -> web server file sharing", a, WEB, SMB, NO),
        (f"{n} -> web server SSH", a, WEB, SSH, NO),
        (f"{n} -> internet web", a, INTERNET, HTTP, YES),
        (f"{n} -> internet ping", a, INTERNET, PING, YES),
    ]
for n, a in (("Management", MGMT), ("HR", HR), ("Finance", FIN)):
    POLICY += [
        (f"{n} -> IT ping", a, IT, PING, NO),
        (f"{n} -> switch SSH", a, SWITCH, SSH, NO),
        (f"{n} -> R1 SSH on the WAN address", a, WAN_IP, SSH, NO),
    ]
POLICY += [
    ("HR -> Finance ping", HR, FIN, PING, NO),
    ("HR -> Finance file sharing", HR, FIN, SMB, NO),
    ("Finance -> HR ping", FIN, HR, PING, NO),
    ("Management -> HR ping", MGMT, HR, PING, NO),
    ("Management -> Finance ping", MGMT, FIN, PING, NO),
    ("IT admin 1 -> Finance ping", ADMIN, FIN, PING, YES),
    ("IT admin 2 -> Finance remote desktop", ADMIN2, FIN, RDP, YES),
    ("IT admin 1 -> web server SSH", ADMIN, WEB, SSH, YES),
    ("Other IT PC -> Finance ping", IT, FIN, PING, NO),
    ("Other IT PC -> Finance remote desktop", IT, FIN, RDP, NO),
    ("IT -> HR ping", IT, HR, PING, YES),
    ("IT -> HR remote desktop", IT, HR, RDP, YES),
    ("IT -> Management remote desktop", IT, MGMT, RDP, YES),
    ("IT -> HR file sharing", IT, HR, SMB, NO),
    ("IT -> switch SSH", IT, SWITCH, SSH, YES),
    ("IT -> switch ping", IT, SWITCH, PING, YES),
    ("IT -> R1 SSH", IT, "192.168.99.1", SSH, YES),
    ("Web server -> HR ping", WEB, HR, PING, NO),
    ("Web server -> Finance file sharing", WEB, FIN, SMB, NO),
    ("Web server -> internet web", WEB, INTERNET, HTTP, NO),
    ("Switch -> HR ping", SWITCH, HR, PING, NO),
    ("Internet -> R1 ping", INTERNET, WAN_IP, PING, NO),
    ("Internet -> R1 SSH", INTERNET, WAN_IP, SSH, NO),
    ("Internet -> intranet web", INTERNET, WEB, HTTP, NO),
]
for name, src, dst, service, expected in POLICY:
    if src is None:
        ok = enters(f"GigabitEthernet0/0.{service}",
                    Packet("udp", "0.0.0.0", 68, "255.255.255.255", 67, None))
        result = "allowed" if ok else "blocked"
    else:
        result = trace(src, dst, *service)
    wanted = "allowed" if expected else "blocked"
    check(f"{name}: {wanted}", result == wanted, f"was {result}")

# Rules for replies are not stateful, so they must be no wider than the policy needs.
for name, src, dst in (("Finance -> other IT PC", FIN, IT), ("HR -> Finance", HR, FIN),
                       ("Management -> HR", MGMT, HR), ("Switch -> HR", SWITCH, HR)):
    leaks = [p for p in (Packet("tcp", src, 22, dst, 50000, "established"),
                         Packet("icmp", src, None, dst, None, "echo-reply"))
             if enters(port_of(src), p)]
    check(f"{name}: forged replies are blocked", not leaks)

print(f"\n{passed} of {passed + failed} passed")
sys.exit(1 if failed else 0)
