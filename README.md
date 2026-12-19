# NatsuSuzuran.github.io

木户孝允史料中译。站点：https://natsusuzuran.github.io/

页面由 `tools/build.py` 生成，不要手改 `translations/` 下的文件。

生成一本书：

    python3 tools/rtf2html.py <Scrivener同步文件的Draft目录> book.json
    python3 tools/build.py <书的slug> book.json [修订日期]

slug 见 `tools/build.py` 的 `BOOKS`。一次生成一本，其他书的页面只刷新左侧菜单。
日记（kido-takayoshi-nikki）按年分组，网址为 `m年-月.html`（闰月加 r），发布到哪一年由 `until` 控制。
