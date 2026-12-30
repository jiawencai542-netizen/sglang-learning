# 《CUDA 与昇腾（Ascend）运行时与任务调度原理与源码精讲》JSON 编写与校验铁律

## 1. 五大真实开源参考库路径映射（Tab 3 源码对照必须严格遵守）
本教材 Tab 3（`code_mapping.dictionary[].file` 与 `code_mapping.cards[].file`）统一使用**带仓库前缀的相对路径**，校验脚本会自动核验文件真实存在性：
- `cann-runtime/...` → `/home/antigravity/ref_repos/cann-runtime/...`（华为官方开源 CANN Runtime 完整 C++ 源码）
- `open-gpu-kernel-modules/...` → `/home/antigravity/ref_repos/open-gpu-kernel-modules/...`（NVIDIA 官方开源 GPU 内核驱动模块）
- `torch_npu/...` → `/home/antigravity/ref_repos/torch_npu/...`（华为官方 `Ascend/pytorch` `torch_npu/csrc/core/npu/`）
- `pytorch/...` → `/home/antigravity/ref_repos/pytorch/...`（PyTorch 官方 `c10/cuda/`）
- `sglang/...` → `/home/antigravity/jiawencai542-netizen/sglang/...`（SGLang 生产级 CUDA Graph 与 Ascend NPU Graph 运行时后端）

## 2. 写作语言与教学铁律（最高优先级）
1. **专业规范中文**：对标国内经典系统教材与考研辅导书（《王道计算机考研操作系统/计组》《张宇高数讲义》《五年高考三年模拟》）。严禁口语戏谑词（如“传纸条”“档案袋”“百宝箱”），严禁机翻腔。专业术语使用标准中文（首次出现可括号附英文原名，如“硬件提交队列（SQ）”“完成队列（CQ）”“通用门铃寄存器（Doorbell）”“固定功能任务调度增强引擎（FFTS+）”“绿色上下文（Green Context）”）。
2. **原理讲解完全脱码（`principle_blocks`）**：
   - 面向零基础读者，做到**一行 C/C++/Python 代码不看也能彻底学懂本节全部硬件机制、控制面链路、队列调度与内存模型**。
   - **禁止**在 `principle_blocks` 中出现 `<pre>`、代码围栏、核函数调用语法 `<<<...>>>`、原始修饰符或源码类型声明（如 `__global__`、`__device__`、`__shared__`、`threadIdx.`、`blockIdx.`、`template<`、`self.`、`aclrtError `、`cudaError_t `、`NV_STATUS `）！一切 API/函数/结构体映射统一放入 Tab 3（`code_mapping`）。
   - **全面覆盖**：必须讲清“系统痛点本源 → 硬件与软件分层结构/队列拓扑 → 端到端执行与状态机流程 → 边界异常、定量性能代价与跨平台对比”，中文总字数必须 >= 1,500 字（校验最低红线 1,100 字，绝不敷衍简写！）。
   - **克制用图**：每个课时 `principle_blocks` 仅在确实需要控制面链路、环形队列、分层隔离、时序重叠直觉的 1~2 个板块配高信息密度原生 SVG 图（`svg` 字段，上限 3 张），纯规则/选型对比板块使用精炼中文论述与 HTML 表格（`<table class="tb-table">...</table>`），`svg` 设为 `null`。
3. **动态推演沙盘（`sandbox`）**：
   - 4~6 步交互演变，纯中文原理视角（零代码片段），直观演绎 Doorbell 敲门与 GPFIFO 推进、Hyper-Q 假依赖触发与消除、Stream-Ordered 内存复用、CUDA Graph 捕获/重放、Stars SQ/CQ 环形推进与 `EL0009` 流耗尽、FFTS+ AIC/AIV 硬件同步、`NPUQueue` 生产消费解耦、`UpdatableGraph` 原位刷新等过程。
   - 每步必须有 `badge`、`title`、`desc`、`metrics`（2~4 项，tone 取 `"primary"`/`"warning"`/`"success"`）、`status_line`、`points`（2~3 条）以及**原生状态演化 SVG 图**。
4. **进阶源码对照（`code_mapping`）**：
   - 必须先用 `view_file` 或 `run_command` 真实阅读上述 5 大仓库中对应的 C/C++/Python 源码文件，确保路径、类名、函数名、关键字段与行号 100% 真实有效，绝不凭空编造！
   - `dictionary`（4~6 条）：建立“中文核心概念 ↔ 源码类/函数/结构体标识 ↔ 带仓库前缀的真实相对路径 ↔ 系统职责”。
   - `cards`（2~3 张）：每张卡必须**先写清晰的中文设计说明**（`explain_html`：解决什么系统瓶颈、输入参数与状态前提、核心控制流步骤、输出与容错权衡，>= 80 字），再给出精简后的**逐行带中文 `//` 或 `#` 注释的真实源码**（`code`），且 `file` 必须是五大仓库中真实存在的带前缀路径！
5. **全题型习题集（`quiz`）——每考点至少考察 3 遍（推荐 4 遍）**：
   - 必须定义 **5~6 个核心考点**（`K1`..`K5` 或 `K1`..`K6`）。
   - 必须包含全部 4 类题型且总分**严格等于 100 分**：
     - 若 6 考点（`K1..K6`）：`tf` 6题×2分=12、`mc` 6题×3分=18（至少1道 `multi: true` 多选）、`fill` 6题×4分=24（每题2空）、`essay` 4题=46（如 10+10+14+12），合计 **22 题 100 分**！
     - 若 5 考点（`K1..K5`）：`tf` 5题×2分=10、`mc` 5题×4分=20（至少1道 `multi: true` 多选）、`fill` 5题×4分=20（每题2空）、`essay` 4题=50（如 12+12+13+13），合计 **19 题 100 分**！
   - **选择题 `opts` 规范**：每一项必须严格为 `{"v": "A", "t": "A. 选项内容..."}`（`v` 仅为单个大写字母！）。
   - **每道填空题**的 `blanks` 必须包含 2 个空，且给足合理中英文同义词（`accept` 数组），`std` 写规范标准答案。
   - **每道解答题**必须给出 `demo`（详细推演与示范答卷）和 `rubric`（2~4 条采分点，分值之和严格等于该题 `pts`，每条标明所属考点 `k`）。
6. **图文详解册（`solutions`）**：
   - 分 3~5 个专题解析板块覆盖全部题目，**至少 3 个板块配备专属图文解析 SVG**（队列演进图、跨平台架构双轨对照图、时间线甘特图、故障排查决策树等）。

## 3. SVG 编写规范（务必遵守，否则校验报错）
- 必须合法 XML（`&` 写成 `&amp;`，`<` 写成 `&lt;`，`>` 建议写成 `&gt;`，属性用双引号）。
- 必须包含 `viewBox="0 0 W H"`（如 `viewBox="0 0 880 210"`），确保文本在方框内留有足够左右余量，绝不碰边或重叠！
- **严禁**使用 `#fff`、`#ffffff`、`white`、`#000`、`#000000`、`black` 等硬编码明暗色！统一使用 CSS 语义变量：`var(--card)`、`var(--background)`、`var(--foreground)`、`var(--muted-foreground)`、`var(--primary)`、`var(--primary-foreground)`、`var(--border)`、`var(--card-border)`、`var(--success)`、`var(--warning)`、`var(--error)`。
- 所有 `<text>` 的 `font-size` 必须 >= `12`！
- 箭头可直接引用全局预定义标记：`marker-end="url(#arr-p)"`、`url(#arr-m)`、`url(#arr-s)`、`url(#arr-e)`。

## 4. 章节测试卷与期中/期末大考规范
- **章节测试卷（`data/exams/exam_chXX.json`）**：`total_points`: `100`，`duration_min`: `60`，以本章各小节（如 `S1.1..S1.4`）作为考点，至少 20~21 题（判断 6×2 + 选择 6×3 含 2 多选 + 填空 5×4 + 解答 4 题=50），每小节考点至少覆盖 3 遍，至少 3 张解析 SVG。
- **期中/期末统考卷（`exam_midterm.json` / `exam_final.json`）**：`total_points`: `150`，`duration_min`: `120` 或 `150`，`tf` 10×2=20、`mc` 10×4=40（含 >=3 多选）、`fill` 6×5=30（2空）、`essay` 4×15=60，合计 30 题 150 分，至少 5 张解析 SVG。

## 5. JSON 字段速查与硬性校验命令
- 课时 JSON 顶层字段：`id`, `chapter`, `section`, `title`, `subtitle`, `stars`, `prerequisites`, `knowledge_points`, `principle_blocks`, `sandbox`, `code_mapping`, `quiz`, `solutions`。
- 试卷 JSON 顶层字段：`id`, `title`, `subtitle`, `total_points`, `duration_min`, `scope`, `knowledge_points`, `quiz`, `solutions`。
- 每写完一个 JSON 文件，立刻运行：
```bash
python3 /home/antigravity/jiawencai542-netizen/cuda-ascend-runtime-learning/tools/schema_and_build.py --validate <文件路径>
```
必须看到 `[PASS]` 才能进入下一个文件！
