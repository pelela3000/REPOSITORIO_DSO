import json
import os
import socket
import time
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from urllib.request import ProxyHandler, Request, build_opener

from werkzeug.serving import make_server

from app import app


ZAP_URL = "http://zap-ci:8080"
REPORT = Path("reportes-seguridad/zap-actividad322.html")


def main():
    api_key = os.environ["ZAP_API_KEY"]
    opener = build_opener(ProxyHandler({}))

    def zap_get(path):
        request = Request(
            f"{ZAP_URL}{path}",
            headers={"X-ZAP-API-Key": api_key},
        )
        with opener.open(request, timeout=15) as response:
            return response.read()

    if json.loads(zap_get("/JSON/core/view/mode/"))["mode"] != "safe":
        raise RuntimeError("ZAP debe estar en modo safe.")

    session = json.loads(zap_get("/JSON/core/action/newSession/"))
    if session.get("Result") != "OK":
        raise RuntimeError(f"ZAP no pudo iniciar una sesión nueva: {session}")

    app.debug = False
    jenkins_ip = socket.gethostbyname("jenkins")
    with make_server(jenkins_ip, 0, app) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            target = f"http://jenkins:{server.server_port}/hello?name=TEST"
            proxy = HTTPConnection("zap-ci", 8080, timeout=15)
            try:
                proxy.request("GET", target)
                response = proxy.getresponse()
                body = response.read()
                if response.status != 200 or body.strip() != b"Hello, TEST!":
                    raise RuntimeError(
                        f"Flask respondió HTTP {response.status} a través de ZAP."
                    )
            finally:
                proxy.close()
        finally:
            server.shutdown()
            worker.join()

    deadline = time.monotonic() + 60
    while True:
        time.sleep(1)
        pending = json.loads(zap_get("/JSON/pscan/view/recordsToScan/"))
        if int(pending["recordsToScan"]) == 0:
            break
        if time.monotonic() >= deadline:
            raise RuntimeError("ZAP no terminó el análisis pasivo en 60 segundos.")

    report = zap_get("/OTHER/core/other/htmlreport/")
    if not report.lstrip().lower().startswith((b"<!doctype html", b"<html")):
        raise RuntimeError("ZAP no devolvió un informe HTML.")

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_bytes(report)
    print(f"Informe ZAP generado: {REPORT}")


if __name__ == "__main__":
    main()
