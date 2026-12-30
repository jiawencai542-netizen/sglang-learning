# CUDA 与大模型 GPU 算子开发中文专业教材 JSON 编写与校验铁律

## 1. 写作语言与教学铁律（最高优先级）
1. **专业规范中文**：对标国内经典工科教材与考研辅导书（《王道计算机考研》《张宇高数讲义》《五年高考三年模拟》）。严禁口语戏谑词（如“车间传纸条”“算子百宝箱”等），严禁机翻腔。GPU 体系结构与算子专业术语使用标准中文（首次出现可括号附英文原名，如“流多处理器（SM）”“线程束（Warp）”“张量核心（Tensor Core）”“算术强度（Arithmetic Intensity）”）。
2. **原理讲解完全脱码（`principle_blocks`）**：
   - 面向零基础读者，做到**一行 CUDA/C++/Python 代码不看也能彻底学懂本节全部硬件原理、内存映射与数学推演**。
   - **禁止**在 `principle_blocks` 中出现 `<pre>`、代码围栏、核函数调用语法 `<<<...>>>`、原始修饰符或内置坐标变量（如 `__global__`、`__device__`、`__shared__`、`threadIdx.`、`blockIdx.`、`blockDim.`、`gridDim.`、`template<`、`self.`）！一切代码映射统一放在 Tab 3（`code_mapping`）。
   - **全面覆盖**：必须讲清“硬件与算法问题本源 → 核心体系结构/数学模型与定量计算 → 完整执行与数据流机制 → 边界条件、跨层协同与工程代价”，中文总字数必须 >= 1,400 字（校验最低红线 1,100 字，严禁敷衍简写！）。
   - **克制用图**：每个课时 `principle_blocks` 仅在确实需要空间/存储层次/线程映射/Bank 交错/分块流水线直觉的 1~2 个板块配高信息密度原生 SVG 图（`svg` 字段，上限 3 张），纯规则/数值对照/选型对比板块直接使用精炼中文论述与 HTML 表格（`<table class="tb-table">...</table>`），`svg` 设为 `null`。
3. **动态推演沙盘（`sandbox`）**：
   - 4~6 步交互演变，纯中文原理视角（零代码片段与变量符号），直观演绎硬件状态机、内存事务拆分、Bank 冲突与 Swizzle 避碰、Warp 洗牌蝶形归约、SGEMM 双缓冲流水线、TMA/WGMMA 异步重叠、Online Softmax 递推等过程。
   - 每步必须有 `badge`、`title`、`desc`、`metrics`（2~4 项，tone 取 `"primary"`/`"warning"`/`"success"`）、`status_line`、`points`（2~3 条）以及**原生状态演化 SVG 图**。
4. **进阶源码对照（`code_mapping`）**：
   - 必须先阅读 `/home/antigravity/jiawencai542-netizen/sglang` 中真实存在的 CUDA/PTX/CuTe/Triton 源码文件（`syllabus.json` 中已列出各节锚点），保证仓库相对路径、核函数名、宏/模板与核心逻辑 100% 真实准确，绝不凭空编造！
   - `dictionary`（4~6 条）：建立“中文核心概念 ↔ 源码类/核函数/指令标识 ↔ 真实仓库相对路径 ↔ 工程职责”。
   - `cards`（2~3 张）：每张卡必须**先写清晰的中文设计说明**（`explain_html`：解决什么硬件瓶颈、输入张量与维度约定、核心执行步骤、输出与设计权衡，>= 80 字），再给出精简后的**逐行带中文 `//` 或 `#` 注释的真实源码**（`code`），且 `file` 必须是 `/home/antigravity/jiawencai542-netizen/sglang` 内真实存在的文件相对路径！
5. **全题型习题集（`quiz`）——每考点至少考察 3 遍（推荐 4 遍）**：
   - 必须定义 **5~6 个核心考点**（`K1`..`K5` 或 `K1`..`K6`）。
   - 必须包含全部 4 类题型且总分**严格等于 100 分**：
     - 若 6 考点（`K1..K6`）：`tf` 6题×2分=12、`mc` 6题×3分=18（至少1道 `multi: true` 多选）、`fill` 6题×4分=24（每题2空）、`essay` 4题=46（如 10+10+14+12），合计 **22 题 100 分**！
     - 若 5 考点（`K1..K5`）：`tf` 5题×2分=10、`mc` 5题×4分=20（至少1道 `multi: true` 多选）、`fill` 5题×4分=20（每题2空）、`essay` 4题=50（如 12+12+13+13），合计 **19 题 100 分**！
   - **选择题 `opts` 规范**：每一项必须严格为 `{"v": "A", "t": "A. 选项内容..."}`（`v` 仅为单个大写字母，绝不能把选项全文塞进 `v`！）。
   - 题干以纯中文专业概念、定量核算（Roofline/带宽/Bank号/Occupancy/算术强度）或看图识态命题，必要处配 SVG 题干图。
   - **每道填空题**的 `blanks` 必须包含 2 个空，且给足合理同义词（`accept` 数组涵盖中英文与常见数字格式等价写法），`std` 写规范标准答案。
   - **每道解答题**必须给出 `demo`（详细推导与示范答卷）和 `rubric`（2~4 条采分点，分值之和严格等于该题 `pts`，每条标明所属考点 `k`）。
6. **图文详解册（`solutions`）**：
   - 分 3~5 个专题解析板块覆盖全部题目，**至少 3 个板块配备专属图文解析 SVG**（内存事务拆解图、Bank 冲突正误双轨图、流水线时序甘特图、CuTe 坐标变换图或 Roofline 定位图），配合逐题核对与阅卷采分说明。

## 2. SVG 编写规范（务必遵守，否则校验报错）
- 必须合法 XML（`&` 必须写成 `&amp;`，`<` 必须写成 `&lt;`，`>` 在文本中建议写成 `&gt;`，属性用双引号）。
- 必须包含 `viewBox="0 0 W H"`（如 `viewBox="0 0 840 200"`）。
- **严禁**使用 `#fff`、`#ffffff`、`white`、`#000`、`#000000`、`black` 等硬编码明暗色！统一使用 CSS 语义变量：`var(--card)`、`var(--background)`、`var(--foreground)`、`var(--muted-foreground)`、`var(--primary)`、`var(--primary-foreground)`、`var(--border)`、`var(--card-border)`、`var(--success)`、`var(--warning)`、`var(--error)`。
- 所有 `<text>` 的 `font-size` 必须 >= `12`！
- 箭头可直接引用全局预定义标记：`marker-end="url(#arr-p)"`（主色）、`url(#arr-m)"`（灰）、`url(#arr-s)"`（绿）、`url(#arr-e)"`（红）。

## 3. 章节测试卷与期中/期末大考规范
- **章节测试卷（`data/exams/exam_chXX.json`）**：
  - `total_points`: `100`，`duration_min`: `60`
  - `knowledge_points`: 以本章各小节作为考点（如 `S1.1`, `S1.2`, `S1.3`, `S1.4`）
  - 题量：至少 19~21 题（`tf` 6题×2分=12、`mc` 6题×3分=18 含至少2道多选、`fill` 5题×4分=20、`essay` 4题=50），每个小节考点至少考察 3 遍！
  - `solutions`: 至少 3 张专属图文解析 SVG。
- **期中/期末统考卷（`exam_midterm.json` / `exam_final.json`）**：
  - `total_points`: `150`，`duration_min`: `120`
  - `tf` 10题×2分=20、`mc` 10题×4分=40（含至少3道多选）、`fill` 6题×5分=30（每题2空）、`essay` 4题=60（每题15分），合计 30 题 150 分；至少 4 张专属图文解析 SVG。

## 4. 写完即校验（硬性要求）
每写完一个 JSON 文件，立刻运行：
```bash
python3 /home/antigravity/jiawencai542-netizen/cuda-kernel-learning/tools/schema_and_build.py --validate <文件路径>
```
必须看到 `[PASS]` 才能进入下一个文件！全部写完后再统一验证本组所有文件。

## 5. JSON 字段速查模板（严格对齐渲染与引擎脚本）
- **课时 JSON (`data/sections/chXX_YY.json`) 顶层字段**：
  `id` (如 `"ch00_01"`), `chapter` (整数如 `0`), `section` (如 `"0.1"`), `title`, `subtitle`, `stars` (如 `"★★★★★"`), `prerequisites` (字符串数组，如 `["无前置要求（零基础起点）"]`),
  `knowledge_points`: `[{"id":"K1","name":"...","summary":"..."}, ...]` (5~6个),
  `principle_blocks`: `[{"badge":"一、...","title":"...","k_ids":["K1"],"body_html":"<p>...</p>","svg":"<svg ...>...</svg>"或null,"svg_caption":"图1：..."或""}, ...]` (4~6块，共1~3张SVG),
  `sandbox`: `{"title":"...","subtitle":"...","steps":[{"badge":"第1步","title":"...","desc":"...","metrics":[{"label":"...","value":"...","tone":"primary|warning|success"}],"status_line":"...","points":["...","..."],"svg":"<svg ...>...</svg>"}]}` (4~6步),
  `code_mapping`: `{"intro":"...","dictionary":[{"concept":"...","symbol":"...","file":"python/sglang/...","note":"..."}],"cards":[{"tab_label":"卡片1：...","title":"...","file":"python/sglang/...","lines":"L10-L45","explain_html":"<p>...</p>","code":"// 中文注释\n..."}]}`,
  `quiz`:
  - `tf`: `[{"id":"tf1","k":"K1","pts":2,"text":"...","ans":"T"|"F","ok":"...","bad":"..."}]`
  - `mc`: `[{"id":"mc1","k":"K1","pts":3,"multi":false,"text":"...","svg":null或"<svg...>","opts":[{"v":"A","t":"A. ..."},{"v":"B","t":"B. ..."},{"v":"C","t":"C. ..."},{"v":"D","t":"D. ..."}],"ans":["B"],"ok":"...","bad":"..."}]` (至少1道 `multi: true` 且 `ans` 有2+项)
  - `fill`: `[{"id":"fl1","k":"K1","pts":4,"prompt":"...空1...空2...","blanks":[{"ph":"空1：...","std":"...","accept":["...","..."]},{"ph":"空2：...","std":"...","accept":["...","..."]}]}]`
  - `essay`: `[{"id":"es1","title":"...","pts":12,"ks":["K1","K2"],"prompt":"...","svg":null或"<svg...>","demo":"...","rubric":[{"id":"es1_r1","k":"K1","pts":4,"label":"【4分】..."}, ...]}]`
  `solutions`: `[{"title":"专题一：...","svg":"<svg ...>...</svg>"或null,"svg_caption":"图解：...","body_html":"<p>...</p>"}, ...]` (至少3张SVG)
- **试卷 JSON (`data/exams/exam_*.json`) 顶层字段**：
  `id`, `title`, `subtitle`, `total_points` (100或150), `duration_min` (60/120/150), `scope`, `knowledge_points`, `quiz`, `solutions`（期中/期末至少4张解析SVG）。
