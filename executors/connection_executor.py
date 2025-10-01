# executors/connection_executor.py

import subprocess, time, os, signal
from ..log_compat import log

class VPNConnection:
    def __init__(self, ovpn_path, region, ip=None):
        self.ovpn_path = ovpn_path
        self.region = region
        self.ip = ip
        self.process = None

    def start(self):
        try:
            log.info(f"Starting OpenVPN for {self.region} ({self.ip}) using {self.ovpn_path}")
            self.process = subprocess.Popen(
                ['openvpn', '--config', self.ovpn_path, '--daemon'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            time.sleep(3)  # give some time to start
            if self.process.poll() is not None:
                log.error(f"VPN process for {self.region} terminated immediately.")
            else:
                log.info(f"VPN {self.region} started successfully.")
        except Exception as e:
            log.exception(f"Failed to start VPN {self.region}")

    def is_alive(self):
        return self.process and self.process.poll() is None

    def stop(self):
        if self.process and self.is_alive():
            try:
                log.info(f"Stopping VPN {self.region} ({self.ip})")
                self.process.send_signal(signal.SIGTERM)
                time.sleep(1)
                if self.is_alive():
                    self.process.kill()
            except Exception:
                pass
