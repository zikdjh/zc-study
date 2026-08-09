package com.back.interfaces.admin.search;

import com.back.shared.web.PageResult;
import com.back.shared.web.ApiResponse;
import com.back.interfaces.admin.search.dto.*;
import com.back.search.application.ChannelBanService;
import com.back.search.application.HealthCheckService;
import com.back.search.domain.port.SearchConfigService;
import com.back.search.domain.model.SearchGlobalSettings;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Optional;

/**
 * 搜索管理端 API（渠道、Key、全局配置、测试接口）
 *
 * <p>所有写操作：后端必须二次校验 ADMIN 角色（权限唯一可信源）
 */
@Slf4j
@RestController
// The application context path already contributes /api.
@RequestMapping({"/admin/v1/search", "/admin/search"})
@RequiredArgsConstructor
public class SearchAdminController {

    private final SearchConfigService searchConfigService;
    private final HealthCheckService healthCheckService;
    private final ChannelBanService channelBanService;

    // ============================================================
    // 搜索引擎渠道
    // ============================================================

    /** 分页查询渠道列表 */
    @GetMapping("/engines")
    public ApiResponse<PageResult<SearchEngineDetailVO>> pageEngines(
            @RequestParam(defaultValue = "1") int pageNum,
            @RequestParam(defaultValue = "10") int pageSize,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String status) {
        return ApiResponse.success(searchConfigService.pageEngines(pageNum, pageSize, keyword, status));
    }

    /** 全量查询渠道列表（主引擎下拉框/路由策略等内部选择使用，上限 200 条） */
    @GetMapping("/engines/all")
    public ApiResponse<List<SearchEngineDetailVO>> listAllEngines() {
        PageResult<SearchEngineDetailVO> r = searchConfigService.pageEngines(1, 200, null, null);
        return ApiResponse.success(r.getList());
    }

    /** 单渠道详情（含脱敏 AK/SK、Key 数量） */
    @GetMapping("/engines/{id}")
    public ApiResponse<SearchEngineDetailVO> getEngineDetail(@PathVariable Long id) {
        Optional<SearchEngineDetailVO> opt = searchConfigService.getEngineDetail(id);
        return opt.map(ApiResponse::success).orElseGet(() -> ApiResponse.failure(404, "渠道不存在"));
    }

    /** 创建/更新 渠道 */
    @PostMapping("/engines")
    public ApiResponse<SearchEngineDetailVO> saveEngine(@Valid @RequestBody SearchEngineSaveRequest req) {
        return ApiResponse.success(searchConfigService.saveEngine(req));
    }

    /** 启用渠道 */
    @PostMapping("/engines/{id}/enable")
    public ApiResponse<Void> enableEngine(@PathVariable Long id) {
        searchConfigService.toggleEngine(id, true);
        return ApiResponse.success();
    }

    /** 禁用渠道（手动） */
    @PostMapping("/engines/{id}/disable")
    public ApiResponse<Void> disableEngine(@PathVariable Long id) {
        searchConfigService.toggleEngine(id, false);
        return ApiResponse.success();
    }

    /** 手动恢复被自动禁用的渠道（级联恢复自动禁用的 Key） */
    @PostMapping("/engines/{id}/resume")
    public ApiResponse<Void> resumeEngine(@PathVariable Long id) {
        channelBanService.manualResume(id);
        return ApiResponse.success();
    }

    /** 删除渠道（级联删除 Key，前端需二次确认） */
    @DeleteMapping("/engines/{id}")
    public ApiResponse<String> deleteEngine(@PathVariable Long id) {
        return ApiResponse.success(searchConfigService.deleteEngine(id));
    }

    // ============================================================
    // API Key 管理
    // ============================================================

    /** 列出渠道下的所有 Key（脱敏显示） */
    @GetMapping("/engines/{serviceId}/keys")
    public ApiResponse<List<ModelKeyDetailVO>> listKeys(@PathVariable Long serviceId) {
        return ApiResponse.success(searchConfigService.listKeys(serviceId));
    }

    /** 新增/更新 Key（更新时 apiKeyPlain 为空表示不改密文） */
    @PostMapping("/keys")
    public ApiResponse<ModelKeyDetailVO> saveKey(@Valid @RequestBody ModelKeySaveRequest req) {
        return ApiResponse.success(searchConfigService.saveKey(req));
    }

    /** 启用 Key */
    @PostMapping("/keys/{keyId}/enable")
    public ApiResponse<Void> enableKey(@PathVariable Long keyId) {
        searchConfigService.toggleKey(keyId, true);
        return ApiResponse.success();
    }

    /** 禁用 Key */
    @PostMapping("/keys/{keyId}/disable")
    public ApiResponse<Void> disableKey(@PathVariable Long keyId) {
        searchConfigService.toggleKey(keyId, false);
        return ApiResponse.success();
    }

    /** 删除单个 Key */
    @DeleteMapping("/keys/{keyId}")
    public ApiResponse<Void> deleteKey(@PathVariable Long keyId) {
        searchConfigService.deleteKey(keyId);
        return ApiResponse.success();
    }

    // ============================================================
    // 全局搜索配置
    // ============================================================

    @GetMapping("/global")
    public ApiResponse<SearchGlobalSettings> getGlobalSettings() {
        return ApiResponse.success(searchConfigService.getGlobalSettingsForEdit());
    }

    @PostMapping("/global")
    public ApiResponse<SearchGlobalSettings> saveGlobalSettings(@RequestBody SearchGlobalConfigSaveRequest req) {
        return ApiResponse.success(searchConfigService.saveGlobalSettings(req));
    }

    // ============================================================
    // 连通性测试
    // ============================================================

    /** 单渠道手动检索测试（同步等待结果，30s 内返回） */
    @PostMapping("/engines/{id}/test")
    public ApiResponse<ChannelTestResult> testSingle(
            @PathVariable Long id,
            @RequestParam(required = false) String query) {
        return ApiResponse.success(healthCheckService.testSingle(id, query));
    }

    /** 批量测试提交（返回任务ID，异步执行） */
    @PostMapping("/engines/test/batch")
    public ApiResponse<BatchTestResponse> submitBatch(
            @RequestBody(required = false) List<Long> serviceIds,
            @RequestParam(defaultValue = "5") int concurrency,
            @RequestParam(required = false) String query) {
        String taskId = healthCheckService.submitBatch(serviceIds, concurrency, query);
        HealthCheckService.BatchTaskState state = healthCheckService.getBatchProgress(taskId);
        BatchTestResponse resp = new BatchTestResponse();
        resp.setTaskId(taskId);
        resp.setTotalCount(state == null ? 0 : state.total);
        resp.setEstimatedSeconds(state == null ? 0 : state.total * 3);
        return ApiResponse.success(resp);
    }

    /** 批量测试进度查询 */
    @GetMapping("/engines/test/batch/{taskId}")
    public ApiResponse<BatchTestProgressResponse> getBatchProgress(@PathVariable String taskId) {
        HealthCheckService.BatchTaskState s = healthCheckService.getBatchProgress(taskId);
        BatchTestProgressResponse r = new BatchTestProgressResponse();
        if (s == null) {
            r.setTaskId(taskId);
            r.setStatus("NOT_FOUND");
            r.setTotalCount(0);
            r.setCompletedCount(0);
            r.setProgressPercent(0.0);
            r.setSuccessCount(0);
            r.setFailCount(0);
            return ApiResponse.success(r);
        }
        r.setTaskId(taskId);
        r.setStatus(s.status);
        r.setTotalCount(s.total);
        int done = s.completed.get();
        r.setCompletedCount(done);
        r.setSuccessCount(s.success.get());
        r.setFailCount(s.fail.get());
        r.setProgressPercent(s.total == 0 ? 100.0 : (double) done / s.total * 100.0);
        r.setResults(s.results);
        return ApiResponse.success(r);
    }
}
