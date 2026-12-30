# 《CUDA 与大模型 GPU 算子开发原理与源码精讲》离线交互式 HTML 教材

面向中文母语者、零基础起步、循序渐进的系统级 GPU 算子开发交互教材（对标《五年高考三年模拟》×《张宇高数讲义》×《王道计算机考研》体例），全部真实源码精读锚定 `sglang/python/sglang/kernels/` 生产级 CUDA / PTX / CuTe / Triton 算子库。

## 全书交付规模
- **15 章 · 61 节精讲**：上卷（第 0–6 章 · 29 节，GPU 硬件底层与经典 CUDA 算子）＋ 下卷（第 7–14 章 · 32 节，Tensor Core 跨代架构、CUTLASS/CuTe、Triton 编译栈、FlashAttention 1–4 & MLA、低比特量化、MoE、多卡通信融合与 NCU/SASS 工程交付）
- **17 套全真试卷**：15 套 100 分章节测试卷 ＋ 1 套 150 分期中综合模拟卷 ＋ 1 套 150 分期末综合模拟大考卷
- **80 个零外链静态 HTML 页面**（含总控台 `index.html` 与动态高三错题本 `mistake_book.html`）
- **纯中文脱码原理精讲**：204,624 字（单节 2,146–5,093 字，绝不夹杂生硬代码块或 CUDA 语法泄漏）
- **全题型习题库**：1,717 题（判断 / 单选 / 多选 / 双空填空 / 采分点自评解答），366 个核心考点每点至少考察 3 遍（平均 4.37 遍）
- **764 张原生响应式 SVG 图解**：支持亮色/护眼暗色主题切换，零硬编码黑白底色

## 如何离线学习
1. 将本仓库克隆或下载至本地后，直接用任意现代浏览器双击打开根目录下的 **`index.html`** 即可完整使用（100% 离线免翻墙、零外部 CDN 依赖）。
2. 本地浏览器通过独立的 `cuda_tb_*` 存储键自动记录学习进度、分数与错题本（连续重做正确 2 次自动销号），与 `sglang-learning` 教材数据互不干扰。

## 目录结构
- `index.html`：全书总控台与学习进度仪表盘
- `mistake_book.html`：高三动态错题本
- `chapters/ch00_01.html` ~ `chapters/ch14_04.html`：61 节四标签页交互精讲（完整原理精讲 · 动态推演沙盘 · 进阶源码对照 · 全覆盖同步习题与图文详解）
- `exams/exam_ch00.html` ~ `exams/exam_ch14.html`、`exam_midterm.html`、`exam_final.html`：17 套全真模拟试卷
- `assets/textbook.css`、`assets/engine.js`：共享排版样式与前端判卷/沙盘/错题本引擎
- `data/`、`tools/schema_and_build.py`、`tools/AUTHORING_SPEC.md`：结构化数据源、自动化校验与静态构建系统

## 本地重新校验与构建
```bash
python3 tools/schema_and_build.py --build --strict-all
```
