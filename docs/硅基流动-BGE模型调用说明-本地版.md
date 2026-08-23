# 硅基流动 BGE 模型调用说明（Local 版）

## 模型职责

- `BAAI/bge-m3`：将文本转换成向量，用于写入或查询 Zvec。
- `BAAI/bge-reranker-v2-m3`：对向量召回的候选文档按查询相关性重新排序。
- Base URL：`https://api.siliconflow.cn/v1`
- API Key 只在 Local 服务配置界面填写，由后端加密保存。

## Embedding 调用

```powershell
curl.exe -X POST https://api.siliconflow.cn/v1/embeddings `
  -H "Authorization: Bearer $env:SILICONFLOW_API_KEY" `
  -H "Content-Type: application/json" `
  -d '{"model":"BAAI/bge-m3","input":["SQLite 使用 WAL 保证本地读写并发"],"encoding_format":"float"}'
```

读取响应中的 `data[*].embedding`，校验向量维度后写入 Zvec。`bge-m3` 单条输入不能超过 8192 Token；批量输入应按请求大小分批。

## Rerank 调用

```powershell
curl.exe -X POST https://api.siliconflow.cn/v1/rerank `
  -H "Authorization: Bearer $env:SILICONFLOW_API_KEY" `
  -H "Content-Type: application/json" `
  -d '{"model":"BAAI/bge-reranker-v2-m3","query":"如何保证 SQLite 本地并发安全？","documents":["SQLite WAL 允许读写并发。","Zvec 负责向量检索，不负责事务。"],"top_n":2,"return_documents":true}'
```

使用 `results[*].index` 对应候选资源，并按 `relevance_score` 选择最终文档。长文档由后端适配器先分块，再将候选片段交给 Reranker。

## Local 检索链路

```text
文档切片 → bge-m3 Embedding → Zvec 召回 → bge-reranker-v2-m3 重排 → LLM 上下文
```

Local 版固定使用上述两个模型，不在前端模型列表中提供向量或重排序配置。两者统一读取“其它配置”中的硅基流动 API Key；`BAAI/bge-m3` 的 Zvec 索引维度固定为 1024。
