"""Transferências públicas pelo gerenciador de rede da thread do QGIS."""

import hashlib
import time
from qgis.core import QgsNetworkAccessManager
from qgis.PyQt.QtCore import QUrl, QEventLoop, QTimer
from qgis.PyQt.QtNetwork import QNetworkRequest as Request, QNetworkReply

RBMC = "http://170.84.40.52:2101/"
A = Request.Attribute


def quote(value, safe="/"):
    return bytes(
        QUrl.toPercentEncoding(str(value), safe.encode("ascii"))
    ).decode("ascii")


def urlencode(params):
    return "&".join(
        quote(k, "") + "=" + quote(v, "") for k, v in params.items()
    )


def validar_url(url):
    u = QUrl(url)
    if (
        not u.isValid()
        or not u.host()
        or u.userInfo()
        or u.hasFragment()
        or (
            u.scheme() != "https"
            and not (
                u.scheme() == "http"
                and u.host() in ("localhost", "127.0.0.1", "::1")
            )
        )
    ):
        raise ValueError("Use HTTPS ou HTTP em localhost, sem credenciais.")
    return u


def redirect(origin, target):
    u = validar_url(target.toString())
    hf = (
        origin.host() == "huggingface.co"
        and u.port(443) == 443
        and (
            u.host() == "hf.co"
            or u.host().endswith((".hf.co", ".huggingface.co"))
        )
    )
    if origin.scheme() != u.scheme() or (
        origin.authority() != u.authority() and not hf
    ):
        raise ValueError("Redirecionamento para destino não autorizado.")
    return u


def fetch_many(jobs, stop):
    pending = {}
    results = [None] * len(jobs)
    manager = QgsNetworkAccessManager.instance()
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(loop.quit)

    def start(i, u, hops):
        if hops > 8:
            raise ValueError("Excesso de redirecionamentos.")
        req = Request(u)
        req.setAttribute(
            A.RedirectPolicyAttribute,
            Request.RedirectPolicy.ManualRedirectPolicy,
        )
        for attr in (
            A.CookieLoadControlAttribute,
            A.CookieSaveControlAttribute,
            A.AuthenticationReuseAttribute,
        ):
            req.setAttribute(attr, Request.LoadControl.Manual)
        req.setAttribute(
            A.CacheLoadControlAttribute, Request.CacheLoadControl.AlwaysNetwork
        )
        req.setAttribute(A.CacheSaveControlAttribute, False)
        reply = manager.get(req)
        pending[i] = (
            reply,
            hops,
            time.monotonic(),
            bytearray(),
            hashlib.sha256(),
            0,
        )
        reply.setReadBufferSize(524288)
        reply.readyRead.connect(loop.quit)
        reply.finished.connect(loop.quit)

    def release(i):
        reply = pending.pop(i)[0]
        if not reply.isFinished():
            reply.abort()
        reply.deleteLater()

    try:
        for i, (url, limit, fp) in enumerate(jobs):
            if stop():
                raise InterruptedError("Consulta cancelada.")
            start(i, QUrl(url) if url == RBMC else validar_url(url), 0)
        timer.start(100)
        while pending:
            for i, (r, hops, last, data, h, n) in list(pending.items()):
                if stop():
                    raise InterruptedError("Consulta cancelada.")
                url, limit, fp = jobs[i]
                code = r.attribute(A.HttpStatusCodeAttribute)
                if code in (301, 302, 303, 307, 308):
                    target = r.attribute(A.RedirectionTargetAttribute)
                    if url == RBMC or not target or target.isEmpty():
                        raise ValueError("Redirecionamento inválido.")
                    dest = redirect(QUrl(url), r.url().resolved(target))
                    release(i)
                    start(i, dest, hops + 1)
                    continue
                if code is not None and code != 200:
                    raise ValueError(f"Servidor retornou HTTP {code}.")
                if r.bytesAvailable():
                    chunk = bytes(r.read(524288))
                    n += len(chunk)
                    if n > limit:
                        raise ValueError(
                            "Download maior que o tamanho permitido."
                        )
                    if fp is None:
                        data.extend(chunk)
                    else:
                        fp.write(chunk)
                        h.update(chunk)
                    last = time.monotonic()
                    pending[i] = (r, hops, last, data, h, n)
                if time.monotonic() - last > 45:
                    raise TimeoutError("Tempo de resposta excedido.")
                if r.isFinished() and not r.bytesAvailable():
                    if (
                        code != 200
                        or r.error() != QNetworkReply.NetworkError.NoError
                    ):
                        raise OSError(
                            f"Falha na rede do QGIS em {r.url().host()} ({r.error()})."
                        )
                    results[i] = (
                        bytes(data) if fp is None else (n, h.hexdigest())
                    )
                    release(i)
            if pending and not any(
                state[0].bytesAvailable() for state in pending.values()
            ):
                loop.exec()
        return results
    finally:
        timer.stop()
        for i in list(pending):
            release(i)


def download(url, limit, stop, fp=None):
    return fetch_many([(url, limit, fp)], stop)[0]
