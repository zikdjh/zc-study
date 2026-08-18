package com.back.search.infrastructure.provider;

import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResultItem;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.util.*;

/** Exa search API adapter. */
@Component
public class ExaSearchProvider extends AbstractSearchProvider {
    @Override protected String defaultEngineCode() { return "EXA"; }
    @Override protected String buildUrl(SearchRequest r, SearchEngineConfig c) { return normalizeBaseUrl(c.getBaseUrl()) + "/search"; }
    @Override protected HttpHeaders buildHeaders(SearchEngineConfig c) {
        HttpHeaders h = new HttpHeaders(); h.setContentType(MediaType.APPLICATION_JSON); h.setAccept(List.of(MediaType.APPLICATION_JSON));
        if (c.getApiKey() != null) h.set("x-api-key", c.getApiKey().trim()); return h;
    }
    @Override protected Object buildBody(SearchRequest r) {
        int n = r.getTopK() == null ? 10 : Math.max(1, Math.min(100, r.getTopK()));
        return new LinkedHashMap<>(Map.of("query", r.getQuery(), "numResults", n, "contents", Map.of("text", true)));
    }
    @Override protected List<SearchResultItem> extractItems(String raw, SearchRequest r) {
        Map<String,Object> root = parseObj(raw); List<Map<String,Object>> values = list(root.get("results")); List<SearchResultItem> out = new ArrayList<>(); int rank=1;
        for (Map<String,Object> item: values) { String url=text(item,"url"); String content=text(item,"text","snippet"); out.add(SearchResultItem.builder().rank(rank++).title(text(item,"title")).url(url).snippet(content).fullContent(content).source(text(item,"author")).publishedAt(text(item,"publishedDate")).score(number(item,"score")).rawId(urlHash(url)).build()); } return out;
    }
    @Override protected Double normalizeEngineScore(Double score) { return score == null ? 60D : Math.max(0, Math.min(100, score * 100)); }
    static List<Map<String,Object>> list(Object value) { List<Map<String,Object>> out = new ArrayList<>(); if (value instanceof List<?> values) for (Object v: values) if (v instanceof Map<?,?> m) { Map<String,Object> c=new LinkedHashMap<>(); m.forEach((k,x)->c.put(String.valueOf(k),x)); out.add(c); } return out; }
    static String text(Map<String,Object> m,String... keys) { for(String k:keys){Object v=m.get(k);if(v!=null&&!String.valueOf(v).isBlank())return String.valueOf(v);}return "";}
    static Double number(Map<String,Object> m,String... keys) { for(String k:keys)if(m.get(k) instanceof Number n)return n.doubleValue();return null;}
}
