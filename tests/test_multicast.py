"""Multicast client tests on the loopback interface."""

import json
import socket

import pytest

from vscpmulticast import MulticastClient, DatagramError, new_event

KEY = "000102030405060708090A0B0C0D0E0F"
HMAC = "6465666768696A6B6C6D6E6F707172737475767778797A7B7C7D7E7F80818283"
GROUP = "239.192.0.1"


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.parametrize("options", [{}, {"encryption": "aes256", "key": KEY * 2},
                                     {"encryption": 1, "key": KEY, "hmac_key": HMAC}])
def test_send_receive(options):
    port = free_port()
    try:
        a = MulticastClient(GROUP, port, interface="127.0.0.1", loopback=True, **options)
        a.connect()
    except DatagramError as error:
        pytest.skip("No multicast on loopback: {}".format(error))
    b = MulticastClient(GROUP, port, interface="127.0.0.1", loopback=True, **options)
    with a, b:
        b.send(new_event(vscp_class=10, vscp_type=6, data=[1, 2]))
        ev = a.receive(timeout=2)
    assert ev is not None and (ev.vscpclass, ev.vscptype) == (10, 6)


def test_loopback_option():
    for loopback in (False, True):
        client = MulticastClient(GROUP, free_port(), interface="127.0.0.1", loopback=loopback)
        with client:
            value = client._sock.getsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP)
        assert value == int(loopback)


def test_defaults_and_config():
    client = MulticastClient()
    assert (client.group, client.port, client.ttl) == ("224.0.23.158", 9598, 1)
    client = MulticastClient.from_config(json.dumps({"ip": "udp://[ff12::1234]:44444", "ttl": 4}))
    assert (client.group, client.port, client.ttl) == ("ff12::1234", 44444, 4)
    with pytest.raises(ValueError):
        MulticastClient(ttl=256)


def test_not_a_group():
    with pytest.raises(DatagramError):
        MulticastClient("127.0.0.1", free_port()).connect()


def test_link_local_group_needs_interface():
    with pytest.raises(DatagramError):
        MulticastClient("ff02::1", free_port()).connect()
