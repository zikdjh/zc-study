"""SSRF-resistant HTTP streamer for user-approved resource downloads."""

from __future__ import annotations

import ipaddress
import mimetypes
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from app.domain.ports.remote_resource_fetcher import RemoteResourceStream


class _ValidatedRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        target = urljoin(req.full_url, newurl)
        SafeRemoteResourceFetcher.validate_url(target)
        return super().redirect_request(req, fp, code, msg, headers, target)


class SafeRemoteResourceFetcher:
    def __init__(self, timeout_seconds: int = 120) -> None:
        self.timeout_seconds = timeout_seconds
        self._opener = build_opener(_ValidatedRedirectHandler())

    @contextmanager
    def open(self, url: str, *, fallback_name: str) -> Iterator[RemoteResourceStream]:
        self.validate_url(url)
        request = Request(
            url,
            headers={
                "Accept": "*/*",
                "Accept-Encoding": "identity",
                "User-Agent": "AgentLabLocal/0.1 resource-downloader",
            },
        )
        try:
            with self._opener.open(request, timeout=self.timeout_seconds) as response:
                final_url = response.geturl()
                self.validate_url(final_url)
                content_type = response.headers.get_content_type()
                file_name = self._file_name(
                    response.headers.get("Content-Disposition"),
                    final_url,
                    fallback_name,
                    content_type,
                )
                yield RemoteResourceStream(response, file_name, content_type, final_url)
        except HTTPError as error:
            raise RuntimeError(f"远程资源返回 HTTP {error.code}") from error
        except (URLError, TimeoutError, OSError) as error:
            raise RuntimeError(f"远程资源下载失败: {error}") from error

    @staticmethod
    def validate_url(url: str) -> None:
        parsed = urlsplit(url.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("仅允许下载有效的 http 或 https 资源")
        hostname = parsed.hostname.rstrip(".").lower()
        if hostname == "localhost" or hostname.endswith(".localhost"):
            raise ValueError("不允许下载本机或内网地址")
        try:
            addresses = socket.getaddrinfo(
                hostname,
                parsed.port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
        except socket.gaierror as error:
            raise ValueError("无法解析远程资源域名") from error
        if not addresses:
            raise ValueError("无法解析远程资源域名")
        for address in addresses:
            value = str(address[4][0]).split("%", 1)[0]
            if not ipaddress.ip_address(value).is_global:
                raise ValueError("不允许下载本机、内网或保留地址")

    @staticmethod
    def _file_name(
        content_disposition: str | None,
        final_url: str,
        fallback_name: str,
        content_type: str | None,
    ) -> str:
        header_name: str | None = None
        if content_disposition:
            message = Message()
            message["content-disposition"] = content_disposition
            header_name = message.get_filename()
        url_name = Path(unquote(urlsplit(final_url).path)).name
        candidate = header_name or url_name or fallback_name.strip() or "resource"
        if not Path(candidate).suffix and content_type:
            candidate += mimetypes.guess_extension(content_type) or ""
        return candidate
