"""
I2P backend, speaking SAM v3 to a running i2pd or Java I2P router.
"""
import base64
import hashlib
import secrets
import socket


class I2PError(Exception):
    """The I2P router is unreachable or refused a request."""


def address_from_private_key(private_key):
    """Derive the .b32.i2p address from a SAM (I2P base64) private key."""
    raw = base64.b64decode(private_key, altchars=b"-~")
    # Destination: 384 bytes of keys, 1 byte cert type, 2 bytes cert length, cert
    length = 387 + int.from_bytes(raw[385:387], "big")
    digest = hashlib.sha256(raw[:length]).digest()
    return base64.b32encode(digest).decode().rstrip("=").lower() + ".b32.i2p"


class I2P:
    supports_stealth = True  # private services use a web password

    def __init__(self, common):
        self.common = common
        self.address = ("127.0.0.1", 7656)
        self.timeout = 120
        self.services = {}  # service_id -> (session socket, forward socket)
        self.auth_string = None
        self.connected = False

    def _command(self, sock, line):
        """Send one SAM command and return the reply as a dict."""
        try:
            sock.sendall((line + "\n").encode())
            reply = b""
            while not reply.endswith(b"\n"):
                byte = sock.recv(1)
                if not byte:
                    raise I2PError("The I2P router closed the connection")
                reply += byte
        except OSError as e:
            raise I2PError(f"Error talking to the I2P router: {e}")
        words = reply.decode().split()
        values = dict(w.split("=", 1) for w in words if "=" in w)
        if values.get("RESULT", "OK") != "OK":
            raise I2PError(f"I2P router error: {reply.decode().strip()}")
        return values

    def _open(self):
        try:
            sock = socket.create_connection(self.address, timeout=self.timeout)
        except OSError as e:
            raise I2PError(
                f"Can't reach the SAM bridge at {self.address[0]}:{self.address[1]} ({e}). "
                "Is i2pd or I2P running with SAM enabled?"
            )
        try:
            self._command(sock, "HELLO VERSION MIN=3.1")
        except I2PError:
            sock.close()
            raise
        return sock

    def connect(self, connect_timeout=120, local_only=False):
        if local_only:
            return
        settings = self.common.settings
        self.address = (settings.get("sam_address"), int(settings.get("sam_port")))
        self.timeout = connect_timeout
        self._open().close()
        self.connected = True

    def is_authenticated(self):
        return self.connected

    @property
    def connected_to_i2p(self):
        return self.connected

    def get_proxies(self):
        """The router's HTTP proxy, used for webhooks."""
        settings = self.common.settings
        url = f"http://{settings.get('http_proxy_address')}:{settings.get('http_proxy_port')}"
        return {"http": url, "https": url}

    def start_i2p_service(
        self, mode, mode_settings, port, await_publication=True, unix_socket=None
    ):
        """Publish 127.0.0.1:port as an I2P destination and return its address."""
        private_key = mode_settings.get("i2p", "private_key")
        # Replace keys that are too short to be I2P keys
        if not private_key or len(private_key) < 600:
            sock = self._open()
            try:
                private_key = self._command(sock, "DEST GENERATE SIGNATURE_TYPE=7")["PRIV"]
            finally:
                sock.close()

        service_id = "i2pshare-" + secrets.token_hex(8)
        session = self._open()
        forward = None
        try:
            self._command(
                session,
                f"SESSION CREATE STYLE=STREAM ID={service_id} DESTINATION={private_key} "
                "i2cp.leaseSetEncType=4,0",
            )
            forward = self._open()
            self._command(
                forward,
                f"STREAM FORWARD ID={service_id} PORT={port} HOST=127.0.0.1 SILENT=true",
            )
        except I2PError:
            session.close()
            if forward:
                forward.close()
            raise
        # Both sockets must stay open for as long as the service is up
        self.services[service_id] = (session, forward)

        mode_settings.set("i2p", "private_key", private_key)
        mode_settings.set("general", "service_id", service_id)
        if not mode_settings.get("general", "public"):
            password = mode_settings.get("i2p", "client_auth_priv_key")
            if not password:
                password = secrets.token_urlsafe(32)
                mode_settings.set("i2p", "client_auth_priv_key", password)
            self.auth_string = password

        return address_from_private_key(private_key)

    def stop_i2p_service(self, mode_settings):
        service = self.services.pop(mode_settings.get("general", "service_id"), None)
        if service:
            for sock in service:
                sock.close()

    def cleanup(self, wait=True):
        for service in self.services.values():
            for sock in service:
                sock.close()
        self.services = {}
        self.connected = False
