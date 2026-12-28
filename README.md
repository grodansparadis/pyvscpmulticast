# pyvscpmulticast

**Documentation:** <https://grodansparadis.github.io/pyvscpmulticast/>

Send and receive [VSCP](https://www.vscp.org) events on a multicast group from Python, compatible with the VSCP C++ multicast client, the [vscpl2drv-multicast](https://github.com/grodansparadis/vscpl2drv-multicast) driver and VSCP firmware: nanosecond event frames, AES-128/192/256, HMAC authenticated frames, IPv4 and IPv6.

## Install

```bash
pip install pyvscpmulticast
```

Python 3.8 or later.

## Example

```python
from vscpmulticast import MulticastClient, new_event

with MulticastClient()   # group 224.0.23.158, port 9598 as client:
    # CLASS1.MEASUREMENT, TYPE=6 temperature
    client.send(new_event(vscp_class=10, vscp_type=6, data=[0x89, 0x02, 0x00, 0xE6]))
    event = client.receive(timeout=5)
    if event:
        print(event.vscpclass, event.vscptype, bytes(event.data[:event.sizedata]))
```

The [documentation](https://grodansparadis.github.io/pyvscpmulticast/) describes all
settings, the security options and the message format.

## Tests

```bash
pip install pytest
pytest
```

## License

MIT, see [LICENSE](LICENSE). Part of the [VSCP project](https://www.vscp.org).
