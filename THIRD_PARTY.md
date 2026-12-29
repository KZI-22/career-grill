# 模板设计来源

以下版式借鉴并改编自 JobSprout 的 [Typst CV Templates](https://github.com/davidculemann/typst-templates/tree/e5a1484771ee994185110fdb8b4a7941d7ed42b1)，版本 `e5a1484`，[MIT-0](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/LICENSE)。

| career-grill | 参考设计 | 在可编辑 Word 中的实现 |
| --- | --- | --- |
| 创意双栏 | [Slate](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/templates/slate/main.typ) | 深色资料侧栏，正文独立排版；用可跨页的单元格代替浮动元素 |
| 现代商务 | [Gazette](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/templates/gazette/main.typ) · [Timeline](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/templates/timeline/main.typ) · [Atlas](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/templates/atlas/main.typ) | 将日期边栏、纵向时间轴与通栏页眉组合 |
| 应届生、编辑双栏 | [Vertex](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/templates/vertex/main.typ) | 前者把教育与技能并排置顶，后者将相邻短章节成对排版 |
| 学术科研、高级管理 | [Executive](https://github.com/davidculemann/typst-templates/blob/e5a1484771ee994185110fdb8b4a7941d7ed42b1/templates/executive/main.typ) | 前者采用窄栏章节标签，后者拆分姓名和联系方式，再将履历与成果并排 |

这里移植的是版式，不是上游 `.typ` 文件的打包或逐像素复刻。实现使用 python-docx 的段落、制表位、边框与表格；无需安装 Typst，不会把简历提交到外部服务。仓库中的简历内容是独立编写的虚构测试资料，未使用上游示例人物、照片或字体文件。

## Upstream license

```text
MIT No Attribution

Copyright (c) 2026 JobSprout

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

```
