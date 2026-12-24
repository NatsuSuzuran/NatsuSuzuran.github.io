# NatsuSuzuran.github.io

木户孝允史料中译。站点：https://natsusuzuran.github.io/

页面由 `tools/build.py` 生成，不要手改 `translations/` 下的文件。

生成一本书：

    python3 tools/rtf2html.py <Scrivener同步文件的Draft目录> book.json
    python3 tools/build.py <书的slug> book.json [修订日期]

slug 见 `tools/build.py` 的 `BOOKS`。一次生成一本，其他书的页面只刷新左侧菜单。
日记（kido-takayoshi-nikki）按年分组，网址为 `m年-月.html`（闰月加 r），发布到哪一年由 `until` 控制。
逸事（kido-shogiku-ko-itsuji）按篇分组，网址为 `jo.html`／`chu.html`／`ge.html`（上中下篇）和 `jo-01.html`（篇名加篇内序号），`00.html` 是绪言及目录。
左侧菜单的先后照 `BOOKS` 的先后；`menu` 是菜单里显示的书名。
遗文集（kido-takayoshi-ibunshu）按篇分组，网址为 `b02.html`（第二篇）和 `b02-01.html`（篇内序号），篇名、标题取正文首行。

只更新个别篇章（只换这些页的正文和页脚日期）：

    python3 tools/build.py --update <书的slug> part.json [修订日期]
