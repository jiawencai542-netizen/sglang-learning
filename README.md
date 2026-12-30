# 《CUDA 与昇腾（Ascend）运行时与任务调度原理与源码精讲》离线交互式 HTML 教材

面向中文母语者、零基础起步、循序渐进的跨平台 GPU/NPU 运行时系统与任务调度交互教材（对标《五年高考三年模拟》×《张宇高数讲义》×《王道计算机考研》体例），全部真实源码精读锚定五大开源生产仓库：
- **`NVIDIA/open-gpu-kernel-modules`**（NVIDIA 官方开源 GPU 内核驱动：Channel/GPFIFO/Runlist、GSP、MIG、CE、UVM/HMM）
- **`cann/runtime`**（华为官方开源昇腾 CANN Runtime 完整 C++ 源码：`aclrt`、`runtime/core`、Stars SQ/CQ、FFTS+、Fusion SQE、DQS、TSD、TPRT、AI CPU、SOMA、ACLGraph、`msprof`/`adump`/`snapshot`）
- **`Ascend/pytorch` (`torch_npu`)** 与 **`pytorch/pytorch` (`c10/cuda`)**（`CUDAStream`/`NPUQueue`、`CUDACachingAllocator`/`NPUCachingAllocator`、`NPUGraph`、`NPUAffinityController`、`NPURecovery`）
- **`sglang`**（生产级 CUDA Graph 与 Ascend NPU Graph / Allocator 跨平台统一后端）

## 全书交付规模
- **15 章 · 60 节精讲**：上卷（第 0–6 章 · 28 节，OS/PCIe 底座与 NVIDIA CUDA 运行时及调度体系）＋ 下卷（第 7–14 章 · 32 节，开源华为昇腾 CANN 运行时与调度体系及双平台深度对决）
- **17 套全真试卷**：15 套 100 分章节测试卷 ＋ 1 套 150 分期中综合模拟卷 ＋ 1 套 150 分期末综合模拟大考卷
- **79 个零外链静态 HTML 页面**（含总控台 `index.html` 与动态高三错题本 `mistake_book.html`）
- **全题型习题与原生 SVG 图解**：每节覆盖判断 / 单选 / 多选 / 双空填空 / 采分点自评解答，每个核心考点至少考察 3 遍，支持亮色/护眼暗色双主题自适应

## 如何离线学习
1. 将本仓库克隆或下载到本地后，直接用浏览器双击打开根目录下的 **`index.html`** 即可 100% 离线流畅使用（零外部 CDN 依赖）。
2. 浏览器采用独立的 `runtime_tb_*` 本地存储键自动记录学习进度、分数与错题本（连续重做正确 2 次自动销号），与 `sglang-learning`、`cuda-kernel-learning` 两套教材数据完全隔离互不干扰。

## 重新校验与构建
```bash
python3 tools/schema_and_build.py --build --strict-all
```
