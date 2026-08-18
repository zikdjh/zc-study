package com.back.search.infrastructure.provider;

import com.back.search.domain.model.SearchEngineConfig;
import com.back.search.domain.model.SearchRequest;
import com.back.search.domain.model.SearchResultItem;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.util.*;

/** Querit adapter. The endpoint is application-owned; only the API key is user-configurable. */
@Component
public class QueritSearchProvider extends AbstractSearchProvider {
    @Override protected String defaultEngineCode() { return "QUERIT"; }
    @Override protected String buildUrl(SearchRequest r, SearchEngineConfig c) { return normalizeBaseUrl(c.getBaseUrl()) + "/search"; }
    @Override protected HttpHeaders buildHeaders(SearchEngineConfig c) { HttpHeaders h=new HttpHeaders();h.setContentType(MediaType.APPLICATION_JSON);h.setAccept(List.of(MediaType.APPLICATION_JSON));if(c.getApiKey()!=null)h.setBearerAuth(c.getApiKey().trim());return h; }
    @Override protected Object buildBody(SearchRequest r) { int n=r.getTopK()==null?10:Math.max(1,Math.min(50,r.getTopK())); return new LinkedHashMap<>(Map.of("query",r.getQuery(),"num_results",n)); }
    @Override protected List<SearchResultItem> extractItems(String raw, SearchRequest r) { Map<String,Object> root=parseObj(raw); List<Map<String,Object>> values=ExaSearchProvider.list(root.get("results"));if(values.isEmpty())values=ExaSearchProvider.list(root.get("data"));List<SearchResultItem> out=new ArrayList<>();int rank=1;for(Map<String,Object> item:values){String url=ExaSearchProvider.text(item,"url","link");String content=ExaSearchProvider.text(item,"snippet","content","text","description");out.add(SearchResultItem.builder().rank(rank++).title(ExaSearchProvider.text(item,"title","name")).url(url).snippet(content).fullContent(content).source(ExaSearchProvider.text(item,"source","domain")).score(ExaSearchProvider.number(item,"score")).rawId(urlHash(url)).build());}return out; }
}
