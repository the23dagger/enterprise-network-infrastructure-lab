"""Reads the staged configuration files and the lab inventory."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = ["switch", "vlan", "router", "dhcp", "acl", "nat"]
MARKER = re.compile(r"^! ===== DEVICE: (\S+) =====$")
SESSION_LINES = {"enable", "configure terminal", "end", "write memory"}

# name prefix, number of PCs, switch, first port, VLAN
DEPARTMENTS = [
    ("MGMT-PC", 3, "SW1", 1, 10),
    ("HR-PC", 4, "SW1", 4, 20),
    ("FIN-PC", 5, "SW2", 1, 30),
    ("IT-PC", 8, "SW2", 6, 40),
]
# name, address, gateway, DNS, switch, port, VLAN
FIXED = {
    "IT-PC1": ("192.168.40.5", "192.168.40.1", "192.168.50.10"),
    "IT-PC2": ("192.168.40.6", "192.168.40.1", "192.168.50.10"),
}
SERVERS = [
    ("SRV-DNS", "192.168.50.10", "192.168.50.1", "192.168.50.10", "SW1", 21, 50),
    ("SRV-WEB", "192.168.50.20", "192.168.50.1", "192.168.50.10", "SW1", 22, 50),
]


def expand_range(line):
    """'interface range FastEthernet0/1 - 3' -> three interface names."""
    m = re.match(r"interface range ([A-Za-z]+\d+/)(\d+) - (\d+)$", line)
    if not m:
        raise ValueError(f"Cannot read interface range: {line}")
    return [f"{m[1]}{n}" for n in range(int(m[2]), int(m[3]) + 1)]


def load():
    """Return {device: [commands]} with all stages joined and ranges expanded."""
    devices = {}
    for stage in STAGES:
        text = (ROOT / "configurations" / f"{stage}-config.txt").read_text(encoding="utf-8")
        current, block, targets = None, [], None
        for raw in text.splitlines():
            line = raw.strip()
            if m := MARKER.match(line):
                current = devices.setdefault(m[1], [])
                continue
            if not line or line.startswith("!") or line in SESSION_LINES:
                continue
            if current is None:
                raise ValueError(f"{stage}: command before a device marker: {line}")
            if line.startswith("interface range "):
                targets, block = expand_range(line), []
            elif targets and line == "exit":
                for port in targets:
                    current += [f"interface {port}", *block, "exit"]
                targets = None
            elif targets:
                block.append(line)
            else:
                current.append(line)
    return devices


def clients():
    """Yield (name, switch, port, vlan) for every department PC."""
    for prefix, count, switch, first, vlan in DEPARTMENTS:
        for n in range(count):
            yield f"{prefix}{n + 1}", switch, f"FastEthernet0/{first + n}", vlan
