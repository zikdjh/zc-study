"""Multi-provider consensus search for AgentScope tool calls."""

from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from random import SystemRandom
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.application.system_settings_service import SystemSettingsService


class WebSearchService:
    """Search three random providers and rank their result consensus."""

    PROVIDER_CODES = (
        "ANYSEARCH",
        "TAVILY",
        "EXA",
        "BAIDU_WEB_SEARCH",
        "FIRECRAWL",
        "QUERIT",
        "DOUBAO",
        "SEARXNG",
    )
    SAMPLE_SIZE = 3
    _TRACKING_PARAMETERS = {
        "from",
        "source",
        "spm",
        "ref",
        "referrer",
    }

    def __init__(self, settings: SystemSettingsService) -> None:
        self._settings = settings
        self._random = SystemRandom()

    def search(self, query: str, max_results: int = 8) -> dict[str, Any]:
        keyword = query.strip()
        if not keyword:
            raise ValueError("搜索关键词不能为空")
        limit = max(1, min(int(max_results), 10))
        configurations = {
            item["code"]: item
            for item in self._settings.get_search_configuration()["providers"]
        }
        available = [
            code
            for code in self.PROVIDER_CODES
            if self._is_available(configurations.get(code))
        ]
        if len(available) < self.SAMPLE_SIZE:
            raise ValueError(
                f"至少需要 {self.SAMPLE_SIZE} 个已启用且配置有效的网络搜索服务"
            )

        selected = self._random.sample(available, self.SAMPLE_SIZE)
        started = time.perf_counter()
        responses, failures = self._search_providers(selected, keyword)
        successful = [code for code in selected if code in responses]
        if not successful:
            detail = "；".join(
                f"{code}: {message}" for code, message in failures.items()
            )
            raise ValueError(f"本次抽取的三个搜索服务均不可用：{detail}")

        clusters = self._cluster_results(keyword, successful, responses)
        ranked = self._rank_clusters(keyword, successful, clusters)
        bounded = ranked[:limit]
        intersection_total = sum(
            1 for item in ranked if item["isConsensus"]
        )
        average_match = round(
            sum(item["matchScore"] for item in bounded) / len(bounded)
        ) if bounded else 0

        return {
            "query": keyword,
            "provider": "CONSENSUS",
            "providers": selected,
            "successfulProviders": successful,
            "failedProviders": failures,
            "status": "SUCCESS" if len(successful) == self.SAMPLE_SIZE else "PARTIAL",
            "durationMs": round((time.perf_counter() - started) * 1000),
            "total": len(bounded),
            "intersectionTotal": intersection_total,
            "averageMatchScore": average_match,
            "results": bounded,
        }

    def _search_providers(
        self,
        selected: list[str],
        query: str,
    ) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
        responses: dict[str, dict[str, Any]] = {}
        failures: dict[str, str] = {}
        with ThreadPoolExecutor(
            max_workers=self.SAMPLE_SIZE,
            thread_name_prefix="web-search",
        ) as executor:
            futures = {
                executor.submit(self._settings.test_search, code, query): code
                for code in selected
            }
            for future in as_completed(futures):
                code = futures[future]
                try:
                    response = future.result()
                except ValueError as error:
                    failures[code] = str(error)[:200]
                    continue
                except Exception as error:  # noqa: BLE001 - provider boundary
                    failures[code] = f"调用异常: {error.__class__.__name__}"
                    continue
                if response.get("results"):
                    responses[code] = response
                else:
                    failures[code] = "未返回搜索结果"
        return responses, failures

    def _cluster_results(
        self,
        query: str,
        providers: list[str],
        responses: dict[str, dict[str, Any]],
    ) -> list[list[dict[str, Any]]]:
        clusters: list[list[dict[str, Any]]] = []
        for provider in providers:
            raw_results = responses[provider].get("results", [])[:10]
            for rank, raw_item in enumerate(raw_results, start=1):
                if not isinstance(raw_item, dict):
                    continue
                item = self._bounded_result(raw_item)
                item["provider"] = provider
                item["providerRank"] = rank
                item["relevanceScore"] = self._relevance_score(query, item)
                best_cluster: list[dict[str, Any]] | None = None
                best_similarity = 0.0
                for cluster in clusters:
                    similarity = max(
                        self._result_similarity(item, existing)
                        for existing in cluster
                    )
                    if similarity > best_similarity:
                        best_similarity = similarity
                        best_cluster = cluster
                if best_cluster is not None and best_similarity >= 0.78:
                    same_provider = next(
                        (
                            existing
                            for existing in best_cluster
                            if existing["provider"] == provider
                        ),
                        None,
                    )
                    if same_provider is None:
                        best_cluster.append(item)
                    elif item["relevanceScore"] > same_provider["relevanceScore"]:
                        best_cluster[best_cluster.index(same_provider)] = item
                else:
                    clusters.append([item])
        return clusters

    def _rank_clusters(
        self,
        query: str,
        successful_providers: list[str],
        clusters: list[list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        ranked: list[dict[str, Any]] = []
        provider_count = max(1, len(successful_providers))
        for cluster in clusters:
            provider_names = list(dict.fromkeys(item["provider"] for item in cluster))
            representative = max(
                cluster,
                key=lambda item: (
                    item["relevanceScore"],
                    -item["providerRank"],
                ),
            )
            relevance = max(item["relevanceScore"] for item in cluster) / 100
            consensus = len(provider_names) / provider_count
            rank_quality = sum(
                max(0.0, 1 - (item["providerRank"] - 1) / 10)
                for item in cluster
            ) / len(cluster)
            match_score = round(
                100 * (0.5 * relevance + 0.4 * consensus + 0.1 * rank_quality)
            )
            result = {
                key: value
                for key, value in representative.items()
                if key not in {"provider", "providerRank"}
            }
            result.update({
                "providers": provider_names,
                "consensusCount": len(provider_names),
                "isConsensus": len(provider_names) >= 2,
                "matchScore": match_score,
                "matchLevel": self._match_level(match_score),
                "query": query,
            })
            ranked.append(result)
        return sorted(
            ranked,
            key=lambda item: (
                item["isConsensus"],
                item["consensusCount"],
                item["matchScore"],
                item["relevanceScore"],
            ),
            reverse=True,
        )

    @staticmethod
    def _is_available(provider: dict[str, Any] | None) -> bool:
        if not provider or not provider.get("enabled"):
            return False
        if provider.get("code") == "SEARXNG":
            return True
        return any(key.get("enabled") for key in provider.get("keys", []))

    @classmethod
    def _result_similarity(
        cls,
        left: dict[str, Any],
        right: dict[str, Any],
    ) -> float:
        left_url = cls._canonical_url(left.get("sourceUrl") or left.get("url"))
        right_url = cls._canonical_url(right.get("sourceUrl") or right.get("url"))
        if left_url and left_url == right_url:
            return 1.0
        left_title = cls._normalized_title(left.get("title"))
        right_title = cls._normalized_title(right.get("title"))
        if min(len(left_title), len(right_title)) < 8:
            return 0.0
        return SequenceMatcher(None, left_title, right_title).ratio()

    @classmethod
    def _canonical_url(cls, value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            return ""
        try:
            parsed = urlsplit(value.strip())
        except ValueError:
            return ""
        host = parsed.netloc.lower().removeprefix("www.")
        if not host:
            return ""
        path = re.sub(r"/+", "/", parsed.path).rstrip("/") or "/"
        query = urlencode([
            (key, item)
            for key, item in parse_qsl(parsed.query, keep_blank_values=True)
            if not key.lower().startswith("utm_")
            and key.lower() not in cls._TRACKING_PARAMETERS
        ])
        return urlunsplit(("", host, path, query, ""))

    @staticmethod
    def _normalized_title(value: Any) -> str:
        return re.sub(
            r"[^a-z0-9\u3400-\u9fff]+",
            "",
            str(value or "").lower(),
        )

    @classmethod
    def _relevance_score(cls, query: str, item: dict[str, Any]) -> int:
        query_tokens = cls._tokens(query)
        if not query_tokens:
            return 50
        title_tokens = cls._tokens(str(item.get("title") or ""))
        body_tokens = cls._tokens(
            f"{item.get('snippet') or ''} {item.get('sourceName') or ''}"
        )
        title_coverage = len(query_tokens & title_tokens) / len(query_tokens)
        body_coverage = len(query_tokens & body_tokens) / len(query_tokens)
        return round(100 * min(1.0, 0.72 * title_coverage + 0.28 * body_coverage))

    @staticmethod
    def _tokens(value: str) -> set[str]:
        lowered = value.lower()
        tokens = set(re.findall(r"[a-z0-9]+", lowered))
        for segment in re.findall(r"[\u3400-\u9fff]+", lowered):
            if len(segment) == 1:
                tokens.add(segment)
            else:
                tokens.update(
                    segment[index:index + 2]
                    for index in range(len(segment) - 1)
                )
        return tokens

    @staticmethod
    def _match_level(score: int) -> str:
        if score >= 80:
            return "HIGH"
        if score >= 60:
            return "MEDIUM"
        return "LOW"

    @staticmethod
    def _bounded_result(item: dict[str, Any]) -> dict[str, Any]:
        value = {
            "type": "search_result",
            "resultKind": item.get("resultKind") or "article",
            "title": str(item.get("title") or "未命名结果")[:300],
            "url": item.get("url"),
            "sourceUrl": item.get("sourceUrl"),
            "thumbnailUrl": item.get("thumbnailUrl"),
            "sourceName": item.get("sourceName"),
            "snippet": str(item.get("snippet") or "")[:1200] or None,
            "publishedAt": item.get("publishedAt"),
        }
        return {key: field for key, field in value.items() if field is not None}
