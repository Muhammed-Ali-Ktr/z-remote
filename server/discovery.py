"""Yerel ağda otomatik keşif için mDNS / Zeroconf servis yayını."""

from __future__ import annotations

import platform
import socket
from dataclasses import dataclass, field


def get_local_ip() -> str:
    """Bilgisayarın yerel ağdaki birincil IPv4 adresini döndürür."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("10.255.255.255", 1))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            pass
    return "127.0.0.1"


@dataclass
class MdnsAdvertiser:
    """Sunucuyu yerel ağda _zremote._tcp.local. olarak yayınlar."""

    port: int
    udp_port: int
    host_ip: str = field(default_factory=get_local_ip)
    _zeroconf: object | None = None
    _service_info: object | None = None

    def start(self) -> None:
        try:
            from zeroconf import ServiceInfo, Zeroconf

            hostname = socket.gethostname()
            service_type = "_zremote._tcp.local."
            service_name = f"{hostname}.{service_type}"
            self._service_info = ServiceInfo(
                service_type,
                service_name,
                addresses=[socket.inet_aton(self.host_ip)],
                port=self.port,
                properties={
                    "name": hostname,
                    "os": platform.system(),
                    "udp_port": str(self.udp_port),
                    "v": "1",
                },
            )
            self._zeroconf = Zeroconf()
            self._zeroconf.register_service(self._service_info)
        except Exception:
            # mDNS bazı kısıtlı ağlarda veya sanal adaptörlerde başarısız olsa da
            # QR / doğrudan IP bağlantısı çalışmaya devam eder.
            self.stop()

    def stop(self) -> None:
        if self._zeroconf is not None:
            try:
                if self._service_info is not None:
                    self._zeroconf.unregister_service(self._service_info)
                self._zeroconf.close()
            except Exception:
                pass
            finally:
                self._zeroconf = None
                self._service_info = None
