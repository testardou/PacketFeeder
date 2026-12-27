"""Test setup: a guard that keeps every test from putting packets on a network.

Since #6, `.venv/bin/python` may open raw sockets, so any test could replay a PCAP on a real
interface. The guard refuses the sockets that can do it, through a Python audit hook: CPython
calls it from C before creating any socket, whatever the caller (Scapy, socket.socket...) and
the import style, so the code under test can't get around it. Tests that really send come with
#37, in an isolated network namespace.
"""

import socket
import sys
from collections.abc import Iterator

import pytest

# Raw IP sockets (layer 3): the kernel routes them, so they can leave through the real network card
RAW_IP_FAMILIES = (socket.AF_INET, socket.AF_INET6)
# Flags that can be added to a socket type; they don't change what the socket can do
SOCKET_TYPE_FLAGS = socket.SOCK_NONBLOCK | socket.SOCK_CLOEXEC

# Refusals during the running test, kept to fail it even when the code under test catches them
refusals: list[str] = []


class RawSocketBlocked(RuntimeError):
    """A test tried to open a socket that can put packets on a network."""


def refusal_reason(family: int, socket_type: int) -> str | None:
    """Why a socket of this family and type is refused, or None when it is allowed."""
    if family == socket.AF_PACKET:
        return "an AF_PACKET socket (layer 2: raw frames on an interface)"
    if family in RAW_IP_FAMILIES and socket_type & ~SOCKET_TYPE_FLAGS == socket.SOCK_RAW:
        return "a raw IP socket (layer 3: routed by the kernel)"
    # Everything else, e.g. the AF_NETLINK raw sockets Scapy opens to read routes and interfaces
    return None


def guard(event: str, args: tuple[object, ...]) -> None:
    """Audit hook: refuse a socket before the kernel creates it."""
    if event != "socket.__new__":
        return
    # The event's arguments: the socket object, its family, type and protocol
    family, socket_type = args[1], args[2]
    if not (isinstance(family, int) and isinstance(socket_type, int)):
        return
    reason = refusal_reason(family, socket_type)
    if reason is None:
        return
    message = (
        f"Blocked by tests/conftest.py: the test tried to open {reason}. "
        "No test may send packets; tests that really send come with #37."
    )
    refusals.append(message)
    raise RawSocketBlocked(message)


def pytest_configure() -> None:
    # An audit hook can't be removed: it is installed once, for the whole session
    sys.addaudithook(guard)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call() -> Iterator[None]:
    """Fail the test if a socket was refused but the code under test caught the error.

    A test that expects a refusal clears `refusals` itself.
    """
    refusals.clear()
    # The test runs here. When it raises (a refusal it didn't catch), the error comes out of
    # this yield and the check below is skipped: the test fails once, with that error.
    yield
    if refusals:
        pytest.fail("\n".join(refusals), pytrace=False)
