# 生成可编辑 Word 与 PDF

脚本在本地运行，不调用模型、不联网。使用宿主自带或已有的 Python 3 环境，优先检查 `import docx, pypdf` 及 `soffice` 或 `libreoffice`。若有依赖定位工具，先用它找 Python 和转换器。缺依赖且允许安装时在临时虚拟环境使用 `python -m pip install -r scripts/requirements.txt`，不直接改系统。生成 Word 仅需 python-docx；PDF 另需 pypdf、LibreOffice 和中文字体。缺转换器时可单独生成 Word 并说明。不能生成文件时先给可复制正文，不能谎称已导出。

## 整理内容

相对于 Skill 根目录定位 [数据结构](../../assets/resume.schema.json) 和 [中文单栏模板](../../assets/templates/zh-classic.json)。在任务私有临时目录写 UTF-8 JSON，不写入 Skill，不把用户信息放进命令行参数。只放要印在简历上的内容，省略空字段。下例仅示意结构，禁止沿用其中的虚构事实。

```json
{
  "name": "示例姓名",
  "target": "运营实习生",
  "contact": ["杭州", "sample@example.com"],
  "sections": [{
    "heading": "校园实践",
    "entries": [{
      "title": "读书会",
      "role": "活动组成员",
      "date": "2025.03 至 2025.06",
      "bullets": ["用 Excel 核对报名名单，按场次整理签到记录。"]
    }]
  }]
}
```

可选 `summary` 在联系方式下方，`detail` 放在条目标题与要点之间。每个字段一行纯文本，日期用字符串，列表项不加项目符号。逐项对照个人原始资料，确认无缺漏后再生成，脚本只检验结构和文字，不能验证事实。

## 执行与验收

命令示意，执行时用实际解释器、脚本和文件的绝对路径。用新的输出前缀，不含扩展名。默认同时生成两种格式，并自动回读校验；只要一种用 `--format docx` 或 `--format pdf`。有一页限制且输出 PDF 时加 `--max-pages 1`。第二条命令仅用于重新检查已有成品。

```sh
python3 -B scripts/render_resume.py data.json result/运营实习生
python3 -B scripts/validate_resume.py data.json result/运营实习生.docx result/运营实习生.pdf
```

1. 文字校验忽略空白、项目符号和兼容字符差异。提示文字不符时核对日期、符号与中文字体，可用 `--font` 指定已安装的中文字体后重试，不关闭校验。输出文件存在时换名，不能覆盖旧稿。
2. 有渲染能力时逐页查看预览，重点检查姓名与长职位是否挤在一起、日期换行、中文缺字、邮箱和网址、段落截断及跨页孤行。可用 `pdftoppm -scale-to 1300 -png 成品.pdf 预览`。仅导出 Word 时可在临时目录额外转 PDF 检查。超页先去重复、缩短低相关内容，不擅删必留经历或把字缩得难读。遇到无法解决的排版问题要标明草稿状态。
3. 交付用户所需的文件，说明实际未完成的检查。清理本次生成的临时个人数据和预览，未经请求不交付 JSON 或长期留存母版。不要清理用户的原件。
