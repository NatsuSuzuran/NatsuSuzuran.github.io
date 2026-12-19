#!/usr/bin/env python3
"""生成站点页面。用法：python3 tools/build.py <书的json> [修订日期]
json 由 tools/rtf2html.py 从 Scrivener 同步文件转出：{"1":{"title":..,"html":..},...}"""
import json,sys,os,html,datetime,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE="https://natsusuzuran.github.io/"
BOOKS=[{"slug":"kido-shogiku-ko-itsuwa","zh":"木户松菊公逸话","full":"《木户松菊公逸话　史实参照》","orig":"妻木忠太《木戸松菊公逸話》（绪言署昭和十年〔1935年〕三月）","titles":{"1":"绪言及目录"}}]
def page(rel,title,body,active,date):
    up='../'*rel.count('/')
    nav='<li class="top"><a href="%s"%s>总说明</a></li>'%(up+'index.html',' class="on"' if active=='home' else '')
    books=''.join('<li><a href="%stranslations/%s/index.html"%s>%s</a></li>'%(up,b['slug'],' class="on"' if active==b['slug'] else '',b['zh']) for b in BOOKS)
    return f'''<!DOCTYPE html>
<html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><link rel="stylesheet" href="{up}assets/site.css"></head><body>
<aside class="side"><a class="site" href="{up}index.html">木户孝允史料中译</a><div class="sub">译文与校字稿存档</div>
<ul>{nav}</ul><h2>译文</h2><ul>{books}</ul></aside>
<main><div class="wrap">{body}
<footer>最后修订：{date}　·　内容仍在修订，以本站当前版本为准：<a href="{SITE}">{SITE}</a></footer></div></main></body></html>
'''
def write(rel,s):
    p=os.path.join(ROOT,rel); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8').write(s)
def head(first,title):
    """正文首行“某某氏谈话（日期）”与页面标题重复：标题取首行的名称部分，首行只留括号里的日期（去括号）。"""
    m=re.match(r'<p><strong>(.*?氏谈话)（(.*?)）(</strong>|<br />)(.*)</p>$',first,re.S)
    if m:
        rest=m.group(4)
        tail=('<br />'+rest) if m.group(3)=='<br />' else rest
        if m.group(3)=='<br />': return m.group(1),'<p><strong>'+m.group(2)+'<br />'+rest+'</p>'
        return m.group(1),'<p><strong>'+m.group(2)+'</strong>'+rest+'</p>'
    txt=re.sub(r'<[^>]+>','',first).strip()
    if len(txt)>4 and title.startswith(txt): return title,''
    return title,first
def build_book(b,data,date):
    ks=sorted(data,key=int); t=lambda k:b['titles'].get(k,data[k]['title'])
    base='translations/%s/'%b['slug']
    toc=''.join('<li><a href="%02d.html"><span class="n">%d</span><span>%s</span></a></li>'%(int(k),int(k),html.escape(t(k))) for k in ks)
    body=f'<h1>{b["full"]}中译</h1><div class="meta">原著：{b["orig"]}<br>共 {len(ks)} 篇</div><ol class="toc">{toc}</ol>'
    write(base+'index.html',page(base+'index.html',b['zh'],body,b['slug'],date))
    for i,k in enumerate(ks):
        pv='<a href="%02d.html">← %s</a>'%(int(ks[i-1]),html.escape(t(ks[i-1]))) if i else '<span></span>'
        nx='<a href="%02d.html">%s →</a>'%(int(ks[i+1]),html.escape(t(ks[i+1]))) if i+1<len(ks) else '<span></span>'
        ps=data[k]["html"].split('\n\n'); h1,ps[0]=head(ps[0],t(k)); h1=h1 if k not in b['titles'] else t(k)
        body=f'<div class="crumb"><a href="index.html">{b["zh"]}</a>　/　{int(k)}</div><h1>{html.escape(h1)}</h1><article>\n{(chr(10)*2).join(p for p in ps if p)}\n</article><nav class="pn">{pv}{nx}</nav>'
        rel=base+'%02d.html'%int(k)
        write(rel,page(rel,t(k)+' - '+b['zh'],body,b['slug'],date))
if __name__=='__main__':
    date=sys.argv[2] if len(sys.argv)>2 else datetime.date.today().isoformat()
    build_book(BOOKS[0],json.load(open(sys.argv[1],encoding='utf-8')),date)
    A,B='<!-- 总说明：从这一行往下可以直接改 -->','<!-- 总说明到此为止 -->'
    old=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    home=A+old.split(A)[1].split(B)[0]+B   # 保留 index.html 里手改过的总说明
    write('index.html',page('index.html','木户孝允史料中译',home,'home',date))
