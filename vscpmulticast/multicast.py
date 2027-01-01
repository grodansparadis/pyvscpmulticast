# FILE: multicast.py
#
# VSCP multicast client
#
# This file is part of the VSCP (https://www.vscp.org)
#
# The MIT License (MIT)
#
# Copyright (c) 2000-2027 Ake Hedman, Grodans Paradis AB <info@grodansparadis.com>
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""VSCP over multicast."""

from .datagram import DatagramClient

VSCP_MULTICAST_IPV4_ADDRESS_STR = "224.0.23.158"
VSCP_MULTICAST_PORT = 9598
VSCP_DEFAULT_MULTICAST_PORT = 44444


class MulticastClient(DatagramClient):
    """Send and receive VSCP events over multicast (IPv4 or IPv6).

    Joins the group and sends to it. The default group is the VSCP group
    224.0.23.158 on port 9598, as for vscpClientMulticast. ``ttl`` (default 1)
    sets the multicast TTL or hop limit. ``loopback`` (default False) also
    delivers sent events to sockets on this host. An IPv6 group with
    link-local or interface-local scope (ff02::..., ff01::...) needs an
    ``interface``. See DatagramClient for the other arguments.

    Example::

        from vscpmulticast import MulticastClient, new_event

        with MulticastClient(encryption="aes128",
                             key="A4A86F7D7E119BA3F0CD06881E371B98") as client:
            client.send(new_event(vscp_class=10, vscp_type=6,
                                  data=[0x89, 0x02, 0x00, 0xE6]))
            event = client.receive(timeout=5)
    """

    _multicast = True
    _default_host = VSCP_MULTICAST_IPV4_ADDRESS_STR
    _default_port = VSCP_MULTICAST_PORT

    def __init__(self, group=VSCP_MULTICAST_IPV4_ADDRESS_STR, port=VSCP_MULTICAST_PORT, ttl=1,
                 **kwargs):
        if not 0 <= int(ttl) <= 255:
            raise ValueError("ttl must be 0-255")
        super(MulticastClient, self).__init__(group, port, ttl=ttl, **kwargs)

    @property
    def group(self):
        return self.host

    def connect(self):
        import ipaddress
        try:
            address = ipaddress.ip_address(self.host.split("%", 1)[0])
        except ValueError:
            address = None
        if address is not None and not address.is_multicast:
            from .datagram import DatagramError
            raise DatagramError("{} is not a multicast group".format(self.host))
        super(MulticastClient, self).connect()
