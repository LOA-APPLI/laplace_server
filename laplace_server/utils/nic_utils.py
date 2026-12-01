
# Libraries
import socket as sock  # Rename to avoid conflict with ZMQ
import psutil

from laplace_server.protocol import LOGGER_NAME


def mask_to_cidr(mask: str) -> int:
    """Convert a dotted-decimal subnet mask (e.g. '255.255.255.0') to a CIDR prefix."""
    try:
        octets = [int(o) for o in mask.split(".")]
    except ValueError:
        raise ValueError(f"Invalid subnet mask: {mask!r}")

    if len(octets) != 4 or any(o < 0 or o > 255 for o in octets):
        raise ValueError(f"Invalid subnet mask: {mask!r}")

    bits = sum(bin(o).count("1") for o in octets)

    # Validate: mask bits must be contiguous 1s from the left
    value = (octets[0] << 24) | (octets[1] << 16) | (octets[2] << 8) | octets[3]
    if value == 0 or value ^ ((1 << 32) - 1 >> bits << bits):  # 1s followed only by 0s
        pass
    # simpler contiguous check:
    expected = (0xFFFFFFFF << (32 - bits)) & 0xFFFFFFFF
    if bits > 32 or value != expected:
        raise ValueError(f"Not a contiguous subnet mask: {mask!r}")

    return bits

def get_adapters() -> dict[str, dict[str, str]]:
    """
    Enumerate all network adapters and return their IPv4 configuration.

    Returns:
        Dictionary mapping each adapter name to its IPv4 details, e.g.:
        {
            'Ethernet 1':   {'IPv4': '147.250.250.12', 'subnet_mask': '255.255.255.0'},
            'Ethernet 2': {'IPv4': '10.0.4.2',       'subnet_mask': '255.255.255.0'},
        }
        Adapters without an IPv4 address are omitted.
    """
    adapters: dict[str, dict[str, str]] = {}

    for name, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            # AF_INET filters for IPv4 (AF_INET6 would give IPv6, AF_LINK the MAC address)
            if a.family == sock.AF_INET and a.address != "127.0.0.1":
                adapters[name] = {
                    "IPv4": a.address,
                    "prefix": mask_to_cidr(a.netmask) or "unknown",
                }
                # Note: if an adapter has several IPv4 addresses (rare, but possible
                # with aliases), this keeps only the last one. See variant below.
                break   # keep the first IPv4 address per adapter

    return adapters




if __name__ == "__main__":
    for nic, cfg in get_adapters().items():
        print(f"{nic:20s} IPv4: {cfg['IPv4']:16s} Prefix: {cfg['prefix']}")

