# career-grill

帮求职者从「我想找工作」「不知道能干什么」走到可验证的职业选择，也可直接处理转行规划、实习与岗位搜索、招聘要求分析、从零制作简历、优化旧稿、按岗位定制 Word 和 PDF 简历、模拟面试和投递复盘的 Agent Skill。

不要求完整自我介绍、简历或明确的职业目标。先解决你这次来问的事，不把流程当成必须走完的关卡。

## 它能做什么

| 你在问 | 它怎么做 |
| --- | --- |
| 「想找工作」、目标含糊 | 深度访谈，理清取舍 |
| 「没经历，能做什么」 | 从做过的事里发现方向 |
| 「这个方向好进吗」 | 市场调研：门槛、薪资、核实招聘要求 |
| 选哪条路、怎么转行 | 职业规划与时间安排 |
| 做简历、改旧稿、按岗位定制、导出 Word/PDF | 简历制作与优化（带解析/渲染/校验脚本） |
| 找具体职位、筛选列表 | 岗位搜索与投递入口 |
| 当面试官、练习回答 | 模拟面试 |
| 投了没回音、面试后找原因 | 求职复盘 |

每轮只问一件会改变结果的事；能先交付的先交付。你说直接给结果，就停止补问、用现有信息做完。

## 安装

```bash
npx skills add KZI-22/career-grill
```

加 `-g` 为全局安装（所有项目可用）。支持 Claude Code、Codex、Cursor 等兼容 Agent Skills 标准的 agent。

安装后，对你的 agent 说「我想找工作」或「帮我改简历」，它就会按这个流程陪你做。

## 简历模板画廊

**9 套模板，7 种布局。** 你可以直接说「用侧栏版和时间轴版各排一份，内容别改」。不指定时，Agent 会根据投递渠道、职位和经历选择，不需要先填表或选编号。

下图是同一位虚构候选人的 [中文](tests/fixtures/zh.json) 和 [英文](tests/fixtures/en.json) 样稿，用仓库脚本生成 Word 后转成 PDF 截图。点击图片查看大图。

| 创意双栏 · 资料侧栏 | 现代商务 · 日期时间轴 | 应届生 · 教育和技能置顶 |
| :---: | :---: | :---: |
| [![创意双栏](assets/previews/zh-creative.png)](assets/previews/zh-creative.png) | [![现代商务](assets/previews/zh-business.png)](assets/previews/zh-business.png) | [![应届生](assets/previews/zh-graduate.png)](assets/previews/zh-graduate.png) |
| `zh-creative` | `zh-business` | `zh-graduate` |
| **编辑双栏 · 章节并排** | **高级管理 · 职责与成果对照** | **学术科研 · 侧边目录** |
| [![编辑双栏](assets/previews/zh-editorial.png)](assets/previews/zh-editorial.png) | [![高级管理](assets/previews/zh-executive.png)](assets/previews/zh-executive.png) | [![学术科研](assets/previews/zh-academic.png)](assets/previews/zh-academic.png) |
| `zh-editorial` | `zh-executive` | `zh-academic` |
| **经典专业 · 通用单栏** | **极简黑白 · 紧凑单栏** | **英文国际 · 英文单栏** |
| [![经典专业](assets/previews/zh-classic.png)](assets/previews/zh-classic.png) | [![极简黑白](assets/previews/zh-minimal.png)](assets/previews/zh-minimal.png) | [![英文国际](assets/previews/en-professional.png)](assets/previews/en-professional.png) |
| `zh-classic` | `zh-minimal` | `en-professional` |

网申或要求严格按原顺序排版时，优先用底行的无表格单栏（不加照片）。其他模板会按版式移动日期、教育或技能等内容的位置，导出时按实际阅读顺序逐项核对。英文版只负责排版，不会自动翻译。部分布局移植自开源 Typst 设计，详见[来源与许可](THIRD_PARTY.md)；使用时不需要 Typst。

<details>
<summary>在本地试用示例、导出 Word 和 PDF</summary>

在虚拟环境中安装 `scripts/requirements.txt`。PDF 另需 LibreOffice 和相应字体；只有 Word 需求时加 `--format docx`。

```bash
python3 -B scripts/render_resume.py --list-templates
python3 -B scripts/render_resume.py tests/fixtures/zh.json result/panel --template zh-creative
python3 -B scripts/render_resume.py tests/fixtures/zh.json result/timeline --template zh-business
python3 -B scripts/validate_resume.py tests/fixtures/zh.json result/panel.docx result/panel.pdf --template zh-creative
```

默认 `zh-classic`，不会覆盖现有文件。更多参数见[文件交付](references/resume/export.md)。运行 `python3 -B -m unittest discover -s tests` 检查所有 Word 模板；设置环境变量 `CAREER_GRILL_TEST_PDF=1` 可加测 PDF。

</details>

## 结构

```
career-grill/
├── SKILL.md            # 入口：按请求路由到对应参考
├── references/         # 各模块的详细流程（访谈/探索/调研/规划/简历/岗位/模拟面试/复盘）
├── scripts/            # 简历解析、渲染（Word/PDF）、校验脚本
├── assets/             # 简历模板、真实预览图与 schema
└── tests/              # 虚构样稿与导出回归测试
```

## License

MIT
