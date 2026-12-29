import base64, importlib.util, os, socketserver, threading

spec = importlib.util.spec_from_file_location(
    "i2p", os.path.join(os.path.dirname(__file__), "..", "i2pshare_cli", "i2p.py"))
i2p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(i2p)

KEY = base64.b64encode(bytes(700), altchars=b"-~").decode()
log = []


class FakeSAM(socketserver.StreamRequestHandler):
    def handle(self):
        for line in self.rfile:
            log.append(line.decode().strip())
            if line.startswith(b"DEST"):
                self.wfile.write(f"DEST REPLY PUB=x PRIV={KEY}\n".encode())
            else:
                self.wfile.write(b"REPLY RESULT=OK\n")


class Store(dict):
    def get(self, group, key=None):
        return dict.get(self, (group, key))

    def set(self, group, key, value):
        self[(group, key)] = value


def test_service_lifecycle():
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), FakeSAM)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    service = i2p.I2P(None)
    service.address = server.server_address
    settings = Store()
    host = service.start_i2p_service("share", settings, 17600)
    assert host.endswith(".b32.i2p") and len(host) == 60
    assert any("STREAM FORWARD" in c and "PORT=17600" in c for c in log)
    password = service.auth_string
    service.stop_i2p_service(settings)
    assert service.services == {}
    # A restart keeps the same address and password
    assert service.start_i2p_service("share", settings, 17600) == host
    assert service.auth_string == password
    service.cleanup()
    server.shutdown()
