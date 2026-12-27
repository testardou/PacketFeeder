"""The guard in conftest.py: no test can open a socket that puts packets on a network."""

import socket
from pathlib import Path

import pytest

# Imported like the replay does (core/replay/send_pcap.py): scapy.all also sets conf.L2socket
from scapy.all import conf

from tests.conftest import RawSocketBlocked, refusal_reason, refusals

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("family", "socket_type"),
    [
        pytest.param(socket.AF_PACKET, socket.SOCK_RAW, id="packet-raw"),
        pytest.param(socket.AF_PACKET, socket.SOCK_DGRAM, id="packet-dgram"),
        pytest.param(socket.AF_INET, socket.SOCK_RAW, id="ipv4-raw"),
        pytest.param(socket.AF_INET6, socket.SOCK_RAW, id="ipv6-raw"),
        pytest.param(socket.AF_INET, socket.SOCK_RAW | socket.SOCK_CLOEXEC, id="ipv4-raw-flag"),
    ],
)
def test_refuses_sockets_that_can_send(family: int, socket_type: int) -> None:
    assert refusal_reason(family, socket_type) is not None


@pytest.mark.parametrize(
    ("family", "socket_type"),
    [
        # Scapy reads routes and interfaces this way
        pytest.param(socket.AF_NETLINK, socket.SOCK_RAW | socket.SOCK_CLOEXEC, id="netlink-raw"),
        pytest.param(socket.AF_INET, socket.SOCK_STREAM, id="tcp"),
        pytest.param(socket.AF_INET6, socket.SOCK_DGRAM, id="udp6"),
        pytest.param(socket.AF_UNIX, socket.SOCK_STREAM, id="unix"),
    ],
)
def test_allows_other_sockets(family: int, socket_type: int) -> None:
    assert refusal_reason(family, socket_type) is None


def test_refuses_a_packet_socket() -> None:
    with pytest.raises(RawSocketBlocked, match="AF_PACKET"):
        socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
    refusals.clear()  # Expected refusal: don't fail the test for it


def test_refuses_a_raw_ip_socket() -> None:
    with pytest.raises(RawSocketBlocked, match="raw IP"):
        socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_RAW)
    refusals.clear()


def test_refuses_scapy_layer_2_socket() -> None:
    # The socket sendp() opens to send on an interface
    with pytest.raises(RawSocketBlocked, match="AF_PACKET"):
        conf.L2socket(iface="lo")
    refusals.clear()


def test_allows_a_netlink_socket() -> None:
    # Scapy needs it to read routes; it only talks to the kernel
    with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, socket.NETLINK_ROUTE):
        pass


def test_a_caught_refusal_still_fails_the_test(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytester.makepyfile(
        """
        import socket

        def test_catches_the_refusal():
            try:
                socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
            except Exception:
                pass
        """
    )
    # A separate process, so that this session's guard and its refusals stay out of it.
    # It loads the guard as a plugin, importable from the repo root.
    monkeypatch.setenv("PYTHONPATH", str(REPO_ROOT))
    result = pytester.runpytest_subprocess("-p", "tests.conftest")
    # The error was caught, so the test body ends normally: the guard's check fails it
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*Blocked by tests/conftest.py*AF_PACKET*"])
