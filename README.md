# 大模型推理系统、GPU 算子与异构运行时全栈中文交互教材库

本仓库收录三套面向中文母语者、零基础起步、严格循序渐进的**离线交互式 HTML 教材 + 出版级矢量 PDF 完整版**（对标《五年高考三年模拟》×《张宇高数讲义》×《王道计算机考研》体例），通过 **3 个完全独立的 Git 分支**隔离维护，互不污染；`main` 分支作为全库总导航索引。

---

## 一、三套独立分支教材总览（HTML 交互版 + 完整矢量 PDF 版）

| 独立分支 | 教材名称 | 章节与课时 | 考试试卷 | HTML 总页数 | 题库规模 / SVG 图解 | 完整矢量 PDF（分分支存放） |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **[`sglang`](https://github.com/jiawencai542-netizen/sglang-learning/tree/sglang)** | 《SGLang 大模型推理系统原理与源码精讲》 | 16 章 · 59 节 | 16 章测 + 期中/期末 (18 卷) | 79 页 | 1,692 题 / 769 张 | [PDF 下载（1,315 页 · 25.7 MB · 97 书签）](https://github.com/jiawencai542-netizen/sglang-learning/blob/sglang/pdf/SGLang%E5%A4%A7%E6%A8%A1%E5%9E%8B%E6%8E%A8%E7%90%86%E7%B3%BB%E7%BB%9F%E5%8E%9F%E7%90%86%E4%B8%8E%E6%BA%90%E7%A0%81%E7%B2%BE%E8%AE%B2.pdf) |
| **[`cuda-kernel`](https://github.com/jiawencai542-netizen/sglang-learning/tree/cuda-kernel)** | 《CUDA 与大模型 GPU 算子开发原理与源码精讲》 | 15 章 · 61 节 | 15 章测 + 期中/期末 (17 卷) | 80 页 | 1,717 题 / 764 张 | [PDF 下载（1,297 页 · 27.1 MB · 97 书签）](https://github.com/jiawencai542-netizen/sglang-learning/blob/cuda-kernel/pdf/CUDA%E4%B8%8E%E5%A4%A7%E6%A8%A1%E5%9E%8BGPU%E7%AE%97%E5%AD%90%E5%BC%80%E5%8F%91%E5%8E%9F%E7%90%86%E4%B8%8E%E6%BA%90%E7%A0%81%E7%B2%BE%E8%AE%B2.pdf) |
| **[`cuda-ascend-runtime`](https://github.com/jiawencai542-netizen/sglang-learning/tree/cuda-ascend-runtime)** | 《CUDA 与昇腾（Ascend）运行时与任务调度原理与源码精讲》 | 15 章 · 60 节 | 15 章测 + 期中/期末 (17 卷) | 79 页 | 1,695 题 / 707 张 | [PDF 下载（1,203 页 · 26.7 MB · 96 书签）](https://github.com/jiawencai542-netizen/sglang-learning/blob/cuda-ascend-runtime/pdf/CUDA%E4%B8%8E%E6%98%87%E8%85%BE%E8%BF%90%E8%A1%8C%E6%97%B6%E4%B8%8E%E4%BB%BB%E5%8A%A1%E8%B0%83%E5%BA%A6%E5%8E%9F%E7%90%86%E4%B8%8E%E6%BA%90%E7%A0%81%E7%B2%BE%E8%AE%B2.pdf) |

- **三套教材合计**：**46 章 · 180 节精讲 · 52 套全真试卷 · 238 个离线交互 HTML 页面 · 3,815 页出版级 A4 矢量 PDF · 5,104 道全题型习题 · 2,240 张原生矢量 SVG 图解**。
- **三套完整矢量 PDF 特性**：100% 矢量字体与原生 SVG 渲染（任意放大不失真）、自动展开三级 PDF 侧边书签目录（卷 → 章 → 节 / 章测 / 期中期末）、页内可点击总目录、连续全局页码与页眉页脚，完整收录每节原理精讲、分步沙盘图解、先释义后见码真实源码对照、全题型同步练习与图文详解及全部试卷解析，适合平板批注、电脑精读与离线打印。
- **真实开源源码锚定**：
  - `sglang`：`sglang` 主干推理引擎全栈源码（浏览器存储键 `sglang_tb_*`）
  - `cuda-kernel`：`sglang/python/sglang/kernels/` 生产级 CUDA / PTX / CuTe / Triton 算子库（浏览器存储键 `cuda_tb_*`）
  - `cuda-ascend-runtime`：NVIDIA 开源驱动 `open-gpu-kernel-modules` + 华为开源 `cann/runtime` + PyTorch `c10/cuda` + `torch_npu` + `sglang`（浏览器存储键 `runtime_tb_*`）

---

## 二、统一教学体系（四步闭环 + 100% 离线直开）

每套教材的每一节均采用完全一致的四标签页闭环设计：
1. **一、完整原理精讲（纯中文 · 脱码）**：零基础起步，正文不夹杂生硬代码块与源码变量名，配克制的高信息密度原生 SVG 结构图。
2. **二、动态推演沙盘**：4~6 步交互状态演变 + 实时指标读数 + 纯中文推演要点。
3. **三、进阶源码对照（先释义后见码）**：先建立中英概念词典，再按“中文设计逻辑说明 → 逐行中文注释真实开源源码”顺序呈现。
4. **四、全覆盖同步习题与图文详解**：涵盖判断、单选、多选、双空填空与采分点自评解答，每个核心考点至少考察 3~4 遍；交卷自动判分、生成考点掌握度诊断条、解锁定制图文详解 SVG，并将失分题自动归档至本地高三错题本（连续重做正确 2 次自动销号）。

所有页面 **零外部 CDN 依赖**，支持亮色纸张 / 护眼暗色主题切换，下载后可 100% 离线学习；亦可在各分支 `pdf/` 目录下直接获取对应完整版 PDF。

---

## 三、本地切换与离线学习指南

### 方式 A：单目录按需切换分支
```bash
git clone https://github.com/jiawencai542-netizen/sglang-learning.git
cd sglang-learning

git switch sglang               # 切换至 SGLang 推理系统教材
git switch cuda-kernel          # 切换至 CUDA 与大模型 GPU 算子教材
git switch cuda-ascend-runtime  # 切换至 CUDA 与昇腾 CANN 运行时调度教材
```
切换完成后，直接用任意现代浏览器双击根目录下的 **`index.html`** 即可打开学习。三套教材在浏览器中使用完全独立的 `localStorage` 前缀（`sglang_tb_*` / `cuda_tb_*` / `runtime_tb_*`），来回切换分支不会互相覆盖学习进度或错题本。

### 方式 B：用 `git worktree` 同时展开三套教材（推荐）
如果您希望同时对照阅读三套教材而无需来回切分支：
```bash
git clone https://github.com/jiawencai542-netizen/sglang-learning.git
cd sglang-learning
git worktree add ../book-sglang sglang
git worktree add ../book-cuda-kernel cuda-kernel
git worktree add ../book-cuda-ascend-runtime cuda-ascend-runtime
```
随后可分别双击三个目录下的 `index.html` 在浏览器多标签页并行学习（三套教材的浏览器标签图标已通过蓝 `S` / 绿 `C` / 紫 `R` 清晰区分）。

---

## 四、推荐学习路线
1. **零基础硬件与算子内功**：`cuda-kernel`（上卷 GPU 硬件底层与 SGEMM → 下卷 Tensor Core / CuTe / Triton / FlashAttention 1–4 / 量化 / MoE）
2. **异构控制面与调度内功**：`cuda-ascend-runtime`（上卷 NVIDIA Driver / GPFIFO / Hyper-Q / VMM / CUDA Graph / MIG → 下卷华为开源 `cann/runtime` / Stars SQ-CQ / FFTS+ / ACLGraph / `torch_npu` / vNPU / `msprof`）
3. **推理系统全栈工程**：`sglang`（上卷单机调度、RadixAttention 与连续批处理 → 下卷量化、投机解码、多机 PD 分离与 RL 训推）
