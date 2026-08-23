"""Application service for encrypted Local runtime settings."""

from __future__ import annotations

import json
import time
import base64
import binascii
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus, urlparse
from urllib.request import Request, urlopen
from typing import Any
from uuid import uuid4

from app.infrastructure.persistence.repositories.system_setting_repository import (
    SystemSettingRepository,
)
from app.infrastructure.security import SecretCipher


class SystemSettingsService:
    SILICONFLOW_API_KEY = "siliconflow_api_key"
    SEARCH_PROVIDER_CONFIG = "search_provider_configurations"
    SEARCH_PROVIDER_CODES = {
        "ANYSEARCH",
        "TAVILY",
        "EXA",
        "QUERIT",
        "FIRECRAWL",
        "DOUBAO",
        "BAIDU",
        "BAIDU_AI_SEARCH",
        "BAIDU_AI_SEARCH_FAST",
        "BAIDU_WEB_SEARCH",
        "BAIDU_IMAGE_SIMILAR",
        "SEARXNG",
    }
    SEARCH_ENDPOINTS = {
        "ANYSEARCH": "https://api.anysearch.com/v1/search",
        "TAVILY": "https://api.tavily.com/search",
        "EXA": "https://api.exa.ai/search",
        "QUERIT": "https://api.querit.ai/v1/search",
        "FIRECRAWL": "https://api.firecrawl.dev/v1/search",
        "DOUBAO": "https://open.feedcoopapi.com/search_api/global_search",
        "BAIDU": "https://qianfan.baidubce.com/v2/ai_search/web_search",
        "SEARXNG": "http://localhost:8180/search",
    }
    BAIDU_SEARCH_SERVICES = {
        "AI_SEARCH": {
            "name": "智能搜索生成",
            "endpoint": "https://qianfan.baidubce.com/v2/ai_search/chat/completions",
        },
        "AI_SEARCH_FAST": {
            "name": "智能搜索生成（高性能版）",
            "endpoint": "https://qianfan.baidubce.com/v2/ai_search/web_summary",
        },
        "WEB_SEARCH": {
            "name": "百度搜索",
            "endpoint": "https://qianfan.baidubce.com/v2/ai_search/web_search",
        },
        "IMAGE_SIMILAR": {
            "name": "相似图搜索",
            "endpoint": "https://qianfan.baidubce.com/v2/tools/image_similar_info",
        },
    }
    BAIDU_VARIANTS = {
        "BAIDU_AI_SEARCH": "AI_SEARCH",
        "BAIDU_AI_SEARCH_FAST": "AI_SEARCH_FAST",
        "BAIDU_WEB_SEARCH": "WEB_SEARCH",
        "BAIDU_IMAGE_SIMILAR": "IMAGE_SIMILAR",
    }

    def __init__(self, repository: SystemSettingRepository, cipher: SecretCipher) -> None:
        self.repository = repository
        self.cipher = cipher

    def get_siliconflow(self) -> dict[str, Any]:
        plain = self.get_siliconflow_api_key()
        return {"keyConfigured": bool(plain), "apiKeyMasked": self.cipher.mask(plain)}

    def get_siliconflow_api_key(self) -> str | None:
        setting = self.repository.get(self.SILICONFLOW_API_KEY)
        return self.cipher.decrypt(setting.value_cipher) if setting and setting.value_cipher else None

    def save_siliconflow(self, api_key: str | None) -> dict[str, Any]:
        current = self.repository.get(self.SILICONFLOW_API_KEY)
        value = api_key.strip() if api_key else ""
        cipher = self.cipher.encrypt(value) if value else current.value_cipher if current else None
        setting = self.repository.save(self.SILICONFLOW_API_KEY, cipher)
        plain = self.cipher.decrypt(setting.value_cipher) if setting.value_cipher else None
        return {"keyConfigured": bool(plain), "apiKeyMasked": self.cipher.mask(plain)}

    def get_search_configuration(self) -> dict[str, Any]:
        state = self._load_search_configuration()
        providers: list[dict[str, Any]] = []
        for code, value in state.items():
            if code == "BAIDU":
                providers.extend(
                    self._public_provider(variant, value)
                    for variant in self.BAIDU_VARIANTS
                )
            else:
                providers.append(self._public_provider(code, value))
        return {"providers": providers}

    def set_search_provider_enabled(self, provider_code: str, enabled: bool) -> dict[str, Any]:
        state = self._load_search_configuration()
        canonical_code = self._canonical_provider_code(provider_code)
        provider = self._provider_state(state, canonical_code)
        if canonical_code == "BAIDU" and provider_code in self.BAIDU_VARIANTS:
            service = self._baidu_service_state(provider, self.BAIDU_VARIANTS[provider_code])
            service["enabled"] = enabled
            provider["enabled"] = any(
                bool(item.get("enabled"))
                for item in provider["services"].values()
            )
        elif canonical_code == "BAIDU":
            for service in provider["services"].values():
                service["enabled"] = enabled
            provider["enabled"] = enabled
        else:
            provider["enabled"] = enabled
        self._save_search_configuration(state)
        return self._public_provider(provider_code, provider)

    def add_search_key(self, provider_code: str, label: str | None, api_key: str) -> dict[str, Any]:
        canonical_code = self._canonical_provider_code(provider_code)
        if canonical_code == "SEARXNG":
            raise ValueError("本地 SearXNG 不需要 API Key")
        value = api_key.strip()
        if not value:
            raise ValueError("API Key 不能为空")
        state = self._load_search_configuration()
        provider = self._provider_state(state, canonical_code)
        key_owner = self._key_owner(provider_code, provider)
        if canonical_code == "BAIDU":
            key_owner["enabled"] = True
            provider["enabled"] = True
        else:
            provider["enabled"] = True
        key_owner["keys"].append({
            "id": f"{canonical_code.lower()}-{uuid4().hex}",
            "label": (label or "API Key").strip() or "API Key",
            "valueCipher": self.cipher.encrypt(value),
            "enabled": True,
        })
        self._save_search_configuration(state)
        return self._public_provider(provider_code, provider)

    def remove_search_key(self, provider_code: str, key_id: str) -> dict[str, Any]:
        state = self._load_search_configuration()
        provider = self._provider_state(state, self._canonical_provider_code(provider_code))
        key_owner = self._key_owner(provider_code, provider)
        if not any(key.get("id") == key_id for key in key_owner["keys"]):
            raise KeyError("search key not found")
        key_owner["keys"] = [key for key in key_owner["keys"] if key.get("id") != key_id]
        self._save_search_configuration(state)
        return self._public_provider(provider_code, provider)

    def set_search_key_enabled(self, provider_code: str, key_id: str, enabled: bool) -> dict[str, Any]:
        state = self._load_search_configuration()
        provider = self._provider_state(state, self._canonical_provider_code(provider_code))
        key_owner = self._key_owner(provider_code, provider)
        for key in key_owner["keys"]:
            if key.get("id") == key_id:
                key["enabled"] = enabled
                break
        else:
            raise KeyError("search key not found")
        self._save_search_configuration(state)
        return self._public_provider(provider_code, provider)

    def test_search(
        self,
        provider_code: str,
        query: str,
        service_type: str | None = None,
        image_base64: str | None = None,
    ) -> dict[str, Any]:
        provider_code = provider_code.upper()
        if provider_code not in self.SEARCH_PROVIDER_CODES:
            raise ValueError("不支持的搜索服务商")
        canonical_code = self._canonical_provider_code(provider_code)
        selected_service = service_type.upper() if service_type else self.BAIDU_VARIANTS.get(provider_code)
        keyword = query.strip() or (
            "相似图片搜索"
            if canonical_code == "BAIDU" and selected_service == "IMAGE_SIMILAR"
            else ""
        )
        if not keyword:
            raise ValueError("搜索关键词不能为空")
        state = self._load_search_configuration()
        provider = state[canonical_code]
        service_enabled = provider.get("enabled", False)
        key_owner = provider
        if canonical_code == "BAIDU":
            key_owner = self._baidu_service_state(provider, selected_service)
            service_enabled = key_owner.get("enabled", False)
        if not service_enabled:
            raise ValueError("该搜索服务商未启用")
        api_key = self._active_api_key(key_owner)
        started = time.perf_counter()
        if canonical_code == "BAIDU":
            selected_service = selected_service or "WEB_SEARCH"
            if selected_service not in self.BAIDU_SEARCH_SERVICES:
                raise ValueError("不支持的百度搜索服务类型")
            if selected_service == "IMAGE_SIMILAR" and not image_base64:
                raise ValueError("相似图搜索需要上传图片")
        payload, status_code = self._request_search(
            canonical_code,
            keyword,
            api_key,
            selected_service,
            image_base64,
        )
        if canonical_code == "DOUBAO" and isinstance(payload, dict):
            metadata = payload.get("ResponseMetadata")
            api_error = metadata.get("Error") if isinstance(metadata, dict) else None
            if isinstance(api_error, dict):
                code = api_error.get("Code") or "unknown_error"
                message = api_error.get("Message") or "搜索服务返回错误"
                raise ValueError(f"豆包搜索 API 错误 {code}: {message}")
        results = self._normalize_search_results(payload)
        return {
            "provider": provider_code,
            "serviceType": selected_service,
            "query": keyword,
            "ok": True,
            "status": status_code,
            "durationMs": round((time.perf_counter() - started) * 1000),
            "total": len(results),
            "results": results,
        }

    def _active_api_key(self, provider: dict[str, Any]) -> str | None:
        for key in provider.get("keys", []):
            if key.get("enabled", True) and key.get("valueCipher"):
                return self.cipher.decrypt(key["valueCipher"])
        return None

    def _request_search(
        self,
        provider_code: str,
        query: str,
        api_key: str | None,
        service_type: str | None = None,
        image_base64: str | None = None,
    ) -> tuple[Any, int]:
        if provider_code != "SEARXNG" and not api_key:
            raise ValueError("该服务商没有可用的 API Key")
        endpoint = self.SEARCH_ENDPOINTS[provider_code]
        headers = {"Accept": "application/json", "User-Agent": "AgentLab/LocalSearch"}
        method = "POST"
        body: dict[str, Any] | None = None
        if provider_code == "SEARXNG":
            method = "GET"
            endpoint = f"{endpoint}?q={quote_plus(query)}&format=json&categories=general"
        elif provider_code == "TAVILY":
            body = {
                "api_key": api_key,
                "query": query,
                "max_results": 8,
                "include_images": True,
                "include_image_descriptions": True,
            }
        elif provider_code == "EXA":
            headers["Authorization"] = f"Bearer {api_key}"
            body = {"query": query, "numResults": 8, "contents": {"highlights": {}}}
        elif provider_code == "FIRECRAWL":
            headers["Authorization"] = f"Bearer {api_key}"
            body = {"query": query, "limit": 8, "scrapeOptions": {"formats": ["markdown"]}}
        elif provider_code == "ANYSEARCH":
            headers["Authorization"] = f"Bearer {api_key}"
            body = {"query": query, "max_results": 8, "language": "zh-CN", "format": "json"}
        elif provider_code == "QUERIT":
            headers["Authorization"] = f"Bearer {api_key}"
            body = {"query": query, "num_results": 8}
        elif provider_code == "DOUBAO":
            headers["Authorization"] = f"Bearer {api_key}"
            headers["X-Traffic-Tag"] = "skill_web_search_common"
            body = {
                "Query": query,
                "SearchType": "web",
                "DocCount": 8,
                "MaxSnippetLength": 1000,
                "MaxImageCountPerDoc": 0,
            }
        elif provider_code == "BAIDU":
            selected_service = service_type or "WEB_SEARCH"
            service = self.BAIDU_SEARCH_SERVICES[selected_service]
            endpoint = service["endpoint"]
            headers["Authorization"] = f"Bearer {api_key}"
            if selected_service == "IMAGE_SIMILAR":
                encoded_image = image_base64 or ""
                if "," in encoded_image and encoded_image.startswith("data:"):
                    encoded_image = encoded_image.split(",", 1)[1]
                try:
                    decoded_size = len(base64.b64decode(encoded_image, validate=True))
                except (ValueError, binascii.Error) as error:
                    raise ValueError("相似图搜索图片格式无效，请上传 JPG 或 PNG 图片") from error
                if decoded_size > 4 * 1024 * 1024:
                    raise ValueError("相似图搜索图片不能超过 4 MB")
                body = {"image": encoded_image, "count": 10}
            else:
                body = {
                    "messages": [{"role": "user", "content": query}],
                    "search_source": "baidu_search_v2",
                    "resource_type_filter": [
                        {"type": "web", "top_k": 20},
                        {"type": "image", "top_k": 6},
                        {"type": "video", "top_k": 6},
                    ],
                    "stream": False,
                }
                if selected_service == "AI_SEARCH":
                    body["model"] = "ernie-4.5-turbo-32k"
                elif selected_service in {"AI_SEARCH_FAST", "WEB_SEARCH"}:
                    body["edition"] = "standard"
        else:
            headers["Authorization"] = f"Bearer {api_key}"
            body = {"query": query, "limit": 8, "max_results": 8}
        request = Request(
            endpoint,
            data=json.dumps(body).encode("utf-8") if body is not None else None,
            headers={**headers, "Content-Type": "application/json"},
            method=method,
        )
        request_timeout = 120 if provider_code == "BAIDU" and service_type == "AI_SEARCH" else 45
        try:
            with urlopen(request, timeout=request_timeout) as response:  # noqa: S310 - endpoint is fixed above
                raw = response.read().decode("utf-8", errors="replace")
                return json.loads(raw or "{}"), response.status
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:500]
            raise ValueError(f"搜索服务返回 HTTP {error.code}: {detail}") from error
        except URLError as error:
            reason = error.reason
            if isinstance(reason, PermissionError) or getattr(reason, "winerror", None) == 10013:
                raise ValueError("搜索服务连接被本机网络策略拦截（WinError 10013），请检查防火墙、代理或 Python 外网权限") from error
            raise ValueError(f"搜索服务连接失败: {error}") from error
        except (TimeoutError, json.JSONDecodeError) as error:
            raise ValueError(f"搜索服务连接失败: {error}") from error

    @staticmethod
    def _normalize_search_results(payload: Any) -> list[dict[str, Any]]:
        if isinstance(payload, dict):
            data = payload.get("data")
            if isinstance(data, dict):
                data_results = data.get("results") or data.get("items") or []
            else:
                data_results = data
            raw_results = payload.get("results") or data_results or payload.get("items") or []
            doubao_result = payload.get("Result")
            if isinstance(doubao_result, dict):
                raw_results = doubao_result.get("Documents") or []
            baidu_result = payload.get("result")
            if isinstance(baidu_result, dict):
                image_data = baidu_result.get("res_data") or baidu_result.get("data")
                if isinstance(image_data, dict):
                    raw_results = image_data.get("res_items") or image_data.get("items") or raw_results
            references = payload.get("references") or payload.get("References")
            if not references and isinstance(data, dict):
                references = data.get("references") or data.get("References")
            if isinstance(references, list):
                raw_results = [*raw_results, *references]
            choices = payload.get("choices")
            if isinstance(choices, list):
                for choice in choices:
                    if not isinstance(choice, dict):
                        continue
                    message = choice.get("message") or choice.get("delta")
                    answer = message.get("content") if isinstance(message, dict) else None
                    if answer:
                        raw_results.append({
                            "title": "百度智能搜索生成",
                            "content": answer,
                            "source": "百度千帆智能搜索",
                        })
            image_results = payload.get("images") or (data.get("images") if isinstance(data, dict) else []) or []
        else:
            raw_results, image_results = [], []
        if isinstance(raw_results, dict):
            raw_results = raw_results.get("result") or raw_results.get("results") or raw_results.get("items") or []
        normalized: list[dict[str, Any]] = []
        for item in raw_results if isinstance(raw_results, list) else []:
            if not isinstance(item, dict):
                continue
            url = (
                item.get("url")
                or item.get("Url")
                or item.get("link")
                or item.get("source_url")
                or item.get("fromurl")
                or item.get("objurl")
                or item.get("result_page")
            )
            title = item.get("title") or item.get("Title") or item.get("name") or url or "未命名结果"
            image_url = item.get("image") or item.get("image_url") or item.get("imageUrl") or item.get("img_src")
            video_url = item.get("video") or item.get("video_url") or item.get("videoUrl")
            media_type = str(item.get("type") or item.get("result_type") or item.get("template") or "").lower()
            kind = "video" if video_url or "video" in media_type or _is_video_url(url) else "image" if image_url or "image" in media_type or _is_image_url(url) else "article"
            snippet = item.get("content") or item.get("description") or item.get("snippet") or _first_text(item.get("highlight")) or _first_text(item.get("highlights"))
            doubao_snippets = item.get("Snippet")
            if isinstance(doubao_snippets, list):
                snippet = "\n".join(
                    str(part.get("Text", "")).strip()
                    for part in doubao_snippets
                    if isinstance(part, dict) and str(part.get("Type", "")).lower() == "text" and part.get("Text")
                ).strip() or snippet
            published_at = item.get("published_date") or item.get("publishedDate") or item.get("publishedAt") or item.get("page_age")
            document_info = item.get("DocumentInfo")
            if isinstance(document_info, dict):
                published_at = document_info.get("PublishTime") or published_at
            normalized.append({
                "type": "search_result",
                "resultKind": kind,
                "title": str(title),
                "url": video_url or image_url or url,
                "sourceUrl": item.get("sourceUrl") or item.get("source_url") or item.get("fromurl") or item.get("result_page") or url,
                "thumbnailUrl": item.get("thumbnailUrl") or item.get("thumbnail") or item.get("thumb") or image_url or (url if kind == "image" else None),
                "sourceName": item.get("source") or item.get("Source") or item.get("sourceName") or item.get("site_name") or item.get("domain") or item.get("engine") or _hostname(url),
                "snippet": snippet,
                "publishedAt": published_at,
            })
        for item in image_results if isinstance(image_results, list) else []:
            if isinstance(item, str):
                source_name = _hostname(item)
                normalized.append({
                    "type": "search_result",
                    "resultKind": "image",
                    "title": f"网络图片 · {source_name or '搜索结果'}",
                    "url": item,
                    "sourceUrl": item,
                    "thumbnailUrl": item,
                    "sourceName": source_name,
                })
            elif isinstance(item, dict):
                image_url = item.get("url") or item.get("image") or item.get("image_url") or item.get("imageUrl")
                if image_url:
                    source_url = item.get("sourceUrl") or item.get("source_url") or image_url
                    normalized.append({
                        "type": "search_result",
                        "resultKind": "image",
                        "title": item.get("title") or item.get("description") or f"网络图片 · {_hostname(source_url) or '搜索结果'}",
                        "url": image_url,
                        "thumbnailUrl": item.get("thumbnail") or item.get("thumbnailUrl") or image_url,
                        "sourceUrl": source_url,
                        "sourceName": item.get("sourceName") or _hostname(source_url),
                        "snippet": item.get("description") or item.get("snippet"),
                    })
        return normalized[:20]


    def _load_search_configuration(self) -> dict[str, dict[str, Any]]:
        canonical_codes = self.SEARCH_PROVIDER_CODES - set(self.BAIDU_VARIANTS)
        defaults = {
            code: {"enabled": code == "SEARXNG", "keys": []}
            for code in canonical_codes
        }
        defaults["BAIDU"]["services"] = {
            service: {"enabled": False, "keys": []}
            for service in self.BAIDU_SEARCH_SERVICES
        }
        setting = self.repository.get(self.SEARCH_PROVIDER_CONFIG)
        if not setting or not setting.value_cipher:
            return defaults
        try:
            stored = json.loads(self.cipher.decrypt(setting.value_cipher))
        except (ValueError, json.JSONDecodeError):
            return defaults
        if not isinstance(stored, dict):
            return defaults
        for code, value in stored.items():
            if code not in defaults or not isinstance(value, dict):
                continue
            defaults[code]["enabled"] = bool(value.get("enabled", defaults[code]["enabled"]))
            if code == "BAIDU":
                stored_services = value.get("services")
                legacy_keys = self._valid_keys(value.get("keys", []))
                legacy_keys_by_service = {
                    service: [] for service in self.BAIDU_SEARCH_SERVICES
                }
                if len(legacy_keys) == len(self.BAIDU_SEARCH_SERVICES):
                    for service, key in zip(self.BAIDU_SEARCH_SERVICES, legacy_keys, strict=True):
                        legacy_keys_by_service[service] = [key]
                else:
                    legacy_keys_by_service["WEB_SEARCH"] = legacy_keys
                defaults[code]["services"] = {
                    service: self._load_baidu_service(
                        stored_services.get(service) if isinstance(stored_services, dict) else None,
                        defaults[code]["enabled"],
                        legacy_keys_by_service[service],
                    )
                    for service in self.BAIDU_SEARCH_SERVICES
                }
                defaults[code]["enabled"] = any(
                    bool(item.get("enabled"))
                    for item in defaults[code]["services"].values()
                )
                defaults[code]["keys"] = []
            else:
                defaults[code]["keys"] = self._valid_keys(value.get("keys", []))
        return defaults

    def _save_search_configuration(self, state: dict[str, dict[str, Any]]) -> None:
        self.repository.save(self.SEARCH_PROVIDER_CONFIG, self.cipher.encrypt(json.dumps(state)))

    def _provider_state(self, state: dict[str, dict[str, Any]], provider_code: str) -> dict[str, Any]:
        canonical_code = self._canonical_provider_code(provider_code)
        if canonical_code not in state:
            raise ValueError("不支持的搜索服务商")
        return state[canonical_code]

    def _canonical_provider_code(self, provider_code: str) -> str:
        normalized = provider_code.upper()
        if normalized in self.BAIDU_VARIANTS:
            return "BAIDU"
        if normalized not in self.SEARCH_PROVIDER_CODES:
            raise ValueError("不支持的搜索服务商")
        return normalized

    def _key_owner(self, provider_code: str, provider: dict[str, Any]) -> dict[str, Any]:
        normalized = provider_code.upper()
        service_type = self.BAIDU_VARIANTS.get(normalized)
        if normalized == "BAIDU":
            service_type = "WEB_SEARCH"
        if service_type:
            return self._baidu_service_state(provider, service_type)
        return provider

    @staticmethod
    def _baidu_service_state(provider: dict[str, Any], service_type: str | None) -> dict[str, Any]:
        if not service_type:
            raise ValueError("缺少百度搜索服务类型")
        services = provider.setdefault("services", {})
        service = services.setdefault(service_type, {"enabled": False, "keys": []})
        if not isinstance(service, dict):
            service = {"enabled": bool(service), "keys": []}
            services[service_type] = service
        service.setdefault("enabled", False)
        service.setdefault("keys", [])
        return service

    @staticmethod
    def _valid_keys(value: Any) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            return []
        return [
            dict(key) for key in value
            if isinstance(key, dict) and key.get("id") and key.get("valueCipher")
        ]

    def _load_baidu_service(
        self,
        stored_service: Any,
        legacy_enabled: bool,
        legacy_keys: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if isinstance(stored_service, dict):
            return {
                "enabled": bool(stored_service.get("enabled", legacy_enabled)),
                "keys": self._valid_keys(stored_service.get("keys", legacy_keys)),
            }
        return {
            "enabled": bool(stored_service) if stored_service is not None else legacy_enabled,
            "keys": [dict(key) for key in legacy_keys],
        }

    def _public_provider(self, provider_code: str, provider: dict[str, Any]) -> dict[str, Any]:
        canonical_code = self._canonical_provider_code(provider_code)
        service_type = self.BAIDU_VARIANTS.get(provider_code)
        enabled = bool(provider.get("enabled"))
        key_owner = provider
        if canonical_code == "BAIDU" and service_type:
            key_owner = self._baidu_service_state(provider, service_type)
            enabled = bool(key_owner.get("enabled"))
        return {
            "code": provider_code,
            "enabled": enabled,
            "serviceType": service_type,
            "keys": [
                {
                    "id": key["id"],
                    "label": key.get("label") or "API Key",
                    "masked": self.cipher.mask(self.cipher.decrypt(key["valueCipher"])),
                    "enabled": bool(key.get("enabled", True)),
                }
                for key in key_owner.get("keys", [])
            ],
        }


def _first_text(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        for item in value:
            text = _first_text(item)
            if text:
                return text
    if isinstance(value, dict):
        for key in ("text", "content", "snippet", "description"):
            text = _first_text(value.get(key))
            if text:
                return text
    return None


def _hostname(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    return urlparse(value).netloc or None


def _is_image_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return urlparse(value).path.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"))


def _is_video_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    path = parsed.path.lower()
    host = parsed.netloc.lower()
    return path.endswith((".mp4", ".webm", ".mov", ".m3u8")) or any(name in host for name in ("youtube.", "youtu.be", "bilibili.", "vimeo.", "tv.cctv."))
