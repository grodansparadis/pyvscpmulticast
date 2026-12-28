---
layout: default
title: pyvscpmulticast - VSCP over multicast for Python
---

# pyvscpmulticast

Send and receive [VSCP](https://www.vscp.org) events on a multicast group
from Python.

The package uses the same frames and security as the VSCP C++ multicast
client (`vscpClientMulticast` in the
[vscp](https://github.com/grodansparadis/vscp) repository), the
[vscpl2drv-multicast](https://github.com/grodansparadis/vscpl2drv-multicast)
driver and VSCP firmware:

- Event frames with a nanosecond Unix timestamp (packet type 1). Frames of
  the original format (packet type 0) are received too.
- AES-128, AES-192 and AES-256 encryption.
- HMAC authenticated frames, which protect against changed and forged frames.
- IPv4 and IPv6 groups.
- A receive filter, a receive queue and an event callback.

It has been tested against `vscp-multicast-peer` built from
vscpl2drv-multicast with vscp b77097bc: events go both ways, plain,
AES-128/256 and AES+HMAC.

## Install

```bash
pip install pyvscpmulticast
```

Python 3.8 or later. It installs [pyvscp](https://github.com/grodansparadis/pyvscp)
(the event classes) and [pycryptodome](https://pypi.org/project/pycryptodome/)
(AES).

## Quick start

```python
from vscpmulticast import MulticastClient, new_event

# Joins the VSCP group 224.0.23.158 on port 9598
with MulticastClient() as client:
    # CLASS1.MEASUREMENT, TYPE=6 temperature
    client.send(new_event(vscp_class=10, vscp_type=6,
                          guid="FF:FF:FF:FF:FF:FF:FF:FE:00:26:55:CA:00:06:00:01",
                          data=[0x89, 0x02, 0x00, 0xE6]))
    event = client.receive(timeout=5)     # None if nothing came in 5 s
    if event:
        print(event.vscpclass, event.vscptype, bytes(event.data[:event.sizedata]))
```

## Events

Events are `vscp.vscpEventEx` objects from pyvscp. Create one with
`new_event()`:

```python
new_event(head=0, vscp_class=0, vscp_type=0, guid=None, data=b"",
          timestamp_ns=None, obid=0)
```

- `guid` is a string (`"FF:FF:...:01"`, the compact `"::01"` form, or `"-"`
  for all zero) or 16 bytes.
- `data` is up to 512 bytes (bytes or a list of numbers).
- `timestamp_ns` is the time in nanoseconds since 1970-01-01 UTC. The
  default is now.

Received events have the time in the date fields (`year`, `month`, `day`,
`hour`, `minute`, `second`) plus `timestamp`, the microseconds within the
second. `event_timestamp_ns(event)` gives the time as nanoseconds. The time
is kept to the microsecond: the nanoseconds below that are lost, because
pyvscp 0.3 events hold microseconds.

## MulticastClient

```python
MulticastClient(group="224.0.23.158", port=9598, ttl=1, interface=None,
                encryption=0, key=None, hmac_key=None,
                require_encryption=False, filter=None, loopback=False)
```

| Argument | Meaning |
| --- | --- |
| `group`, `port` | The multicast group and port. The client joins the group and sends to it. The VSCP group 224.0.23.158 with port 9598 carries heartbeats and announcements; nodes that share events can use other ports or groups (`VSCP_DEFAULT_MULTICAST_PORT`, 44444, is the default port in the vscp library). |
| `ttl` | Multicast TTL (IPv4) or hop limit (IPv6), 0-255. 1 keeps the events on the local network. |
| `interface` | Network interface: a name (`"eth0"`), an IPv6 interface index or, for IPv4, the interface's address. Needed for IPv6 groups with link or interface scope (`ff02::...`, `ff01::...`). |
| `encryption` | `0`/`"none"`, `1`/`"aes128"`, `2`/`"aes192"` or `3`/`"aes256"`. |
| `key` | The AES key as hex (32, 48 or 64 digits) or bytes. Without a key the VSCP default key is used, as in the C++ client. Use your own key. |
| `hmac_key` | 32-byte HMAC key (64 hex digits). Turns on authenticated frames. Needs AES and an explicit `key` that differs from it. |
| `require_encryption` | Without HMAC: drop frames that are not encrypted with the configured algorithm. By default plain frames are accepted too. |
| `filter` | Receive filter, see below. |
| `loopback` | Also deliver sent events to sockets on this host. Off by default, as in the C++ client. |

Methods:

| Method | Description |
| --- | --- |
| `connect()` | Open the socket, join the group and start the receive thread. |
| `disconnect()` / `close()` | Stop and close. |
| `is_connected()` | True while open. |
| `send(event)` | Send an event to the group. Raises `DatagramError` on failure. |
| `receive(timeout=None)` | The next received event, or `None` after `timeout` seconds (`None` waits for ever, `0` does not wait). |
| `count()` | Events waiting in the receive queue (at most 2000; more are dropped and counted in `dropped`). |
| `clear()` | Empty the receive queue. |
| `set_filter(filter)` | Change the receive filter. |
| `on_event` | Set to a function `f(event)` to get events in the receive thread instead of the queue. |
| `MulticastClient.from_config(config)` | Create a client from the JSON configuration of the C++ client (a dict or a JSON string), see below. |

The client is a context manager: `with MulticastClient(...) as client:`
connects and disconnects.

### Configuration from JSON

`from_config()` takes the keys of the C++ client's configuration:

```json
{
  "ip": "udp://224.0.23.158:9598",
  "ttl": 1,
  "interface": "eth0",
  "encryption": 1,
  "key": "A4A86F7D7E119BA3F0CD06881E371B98",
  "hmac-key": "",
  "require-encryption": false,
  "class-filter": 10, "class-mask": 65535
}
```

`ip` may be `udp://group:port`, `group:port`, `[ipv6-group]:port` or just a
group; `port` overrides the port. An empty `hmac-key` turns HMAC off.

## Receive filter

The filter works as `vscp_doLevel2Filter()`: an event passes when the
bits set in each mask are the same in the event and the filter. A zero mask
lets everything through. Give a `vscp.vscpEventFilter`, or a dict with the
configuration keys (`priority-filter`, `priority-mask`, `class-filter`,
`class-mask`, `type-filter`, `type-mask`, `guid-filter`, `guid-mask`):

```python
client.set_filter({"class-filter": 10, "class-mask": 0xFFFF})   # only class 10
```

## Security

| Setting | Sent | Accepted |
| --- | --- | --- |
| no encryption | plain frames | plain and AES frames (the algorithm is in the frame) |
| `encryption` + `key` | AES-CBC frames | plain and AES frames |
| + `require_encryption` | AES-CBC frames | only frames with the configured algorithm |
| + `hmac_key` | authenticated frames | only authenticated frames with the configured algorithm and keys |

AES without HMAC hides the content, but a changed or replayed frame is not
detected. Use `hmac_key` when that matters. The two keys must be different;
share them with the other nodes in a safe way.

## Frame format

The frames are the same as for VSCP over UDP; see the
[frame format in pyvscpudp](https://grodansparadis.github.io/pyvscpudp/#frame-format).
The `vscpmulticast.frame` module builds and reads them
(`frame.pack(event, encryption, key, hmac_key)` and
`frame.unpack(datagram, encryption, key, hmac_key)`).

## Logging

Dropped frames (bad CRC, wrong key, failed authentication, filtered) are
logged at debug level on the `vscpmulticast.datagram` logger:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Tests

```bash
pip install pytest
pytest
```

The multicast tests use the group 239.192.0.1 on the loopback interface.
The tests against the C++ peer run when it is given:

```bash
VSCP_PEER=/path/to/vscpl2drv-multicast/build/vscp-multicast-peer pytest tests/test_interop.py
```

## Links

- [Source code](https://github.com/grodansparadis/pyvscpmulticast)
- [Changes](https://github.com/grodansparadis/pyvscpmulticast/blob/main/README_CHANGES.md)
- [pyvscpudp](https://grodansparadis.github.io/pyvscpudp/), the same for UDP
- [VSCP over multicast in the specification](https://grodansparadis.github.io/vscp-doc-spec/#/vscp_over_multicast)
- [VSCP project](https://www.vscp.org)
