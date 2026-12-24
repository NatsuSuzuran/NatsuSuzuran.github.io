#!/usr/bin/env python3
"""生成站点页面。用法：python3 tools/build.py <书的slug> <书的json> [修订日期]
json 由 tools/rtf2html.py 从 Scrivener 同步文件的 Draft 目录转出：{"1":{"title":..,"html":..},...}
一次生成一本；其他书的页面只刷新左侧菜单，正文和修订日期不动。
加新书：在 BOOKS 里加一项。"years":True 表示按年分组（同步文件里标题为“明治X年（公历）干支”的
空文件是年份，后面跟各月）；"until" 是发布到明治几年为止；"cut" 是某一篇从哪个段落起不发布。
"parts":True 表示按篇分组（同步文件里标题为“上篇／中篇／下篇　……”或“第X编　……”的空文件是篇／编，后面跟各条／各章；
还没发布的编只建菜单和空页）。"unit" 是条目的量词（默认“篇”）。"upto" 是按篇分组的书发布到第几篇／编为止，后面的只留空页。
"menu" 是左侧菜单里显示的书名（不给时用 "zh"）。BOOKS 的先后就是左侧菜单的先后。
"firstline":True 表示篇名、条目标题都取正文首行（同步文件的文件名写不全）：首行末尾的日期另起一行加粗，编者注另起一行。
只更新个别篇章：python3 tools/build.py --update <slug> <json> [修订日期]。json 只需放有改动的篇章，外加它们所属的年／篇／编的空标题文件；
只换这些页的正文和页脚日期，标题有变化时会报错，改用整本生成。"""
import json,sys,os,html,datetime,re,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE="https://natsusuzuran.github.io/"
NAME="木户孝允史料站"
BOOKS=[{"slug":"kido-takayoshi-nikki","zh":"木户孝允日记","menu":"木户孝允日记（更新中）","full":"《木户孝允日记》","orig":"日本史籍协会编《木戸孝允日記》（第一册例言署昭和七年〔1932年〕十二月）","titles":{"1":"例言"},"years":True,"until":4,"cut":{"1":"译者说明"}},
 {"slug":"kido-takayoshi-ibunshu","zh":"木户孝允遗文集","menu":"木户孝允遗文集（未完）","full":"《木户孝允遗文集》","orig":"妻木忠太《木戸孝允遺文集》（绪言署昭和十七年〔1942年〕六月）","titles":{},"parts":True,"unit":"件","firstline":True},
 {"slug":"shogiku-kido-ko-den","zh":"松菊木户公传","full":"《松菊木户公传》","orig":"木户公传记编纂所（代表者妻木忠太）《松菊木戸公伝》（绪言署昭和二年〔1927年〕二月）","titles":{},"parts":True,"unit":"章"},
 {"slug":"kido-shogiku-ko-itsuji","zh":"木户松菊公逸事","full":"《木户松菊公逸事　史实考证》","orig":"妻木忠太《木戸松菊公逸事》（绪言署昭和七年〔1932年〕十一月）","titles":{"1":"绪言及目录"},"parts":True},
 {"slug":"kido-shogiku-ko-itsuwa","zh":"木户松菊公逸话","full":"《木户松菊公逸话　史实参照》","orig":"妻木忠太《木戸松菊公逸話》（绪言署昭和十年〔1935年〕三月）","titles":{"1":"绪言及目录"}}]
CN={c:i for i,c in enumerate('元二三四五六七八九十',1)}; CN['正']=CN['一']=1
def num(s):
    """元/正/一…十二 → 数字"""
    if s in CN: return CN[s]
    if s.startswith('十'): return 10+CN.get(s[1:],0)
    raise ValueError(s)
def nikki(b,data):
    """按年分组：返回 (例言等前置篇, [年]）。年={n,slug,title,short,months:[{slug,name,html}]}；没有内容的月份跳过。"""
    front=[];years=[]
    for k in sorted(data,key=int):
        t=data[k]['title']; h=data[k]['html']
        m=re.match(r'明治(.+?)年（(\d+)年）\s*(\S*)$',t)
        if m:
            n=num(m.group(1))
            years.append({"n":n,"slug":"m%02d"%n,"title":"明治%s年（%s年）%s"%m.groups(),"short":"明治%s年"%m.group(1),"months":[]}); continue
        if not h.strip(): continue
        if not years: front.append((k,h)); continue
        y=years[-1]; r='r' if t.startswith('闰') else ''
        ms='-'.join('%02d'%num(x) for x in re.findall(r'([正一二三四五六七八九十]+)月',t))
        y["months"].append({"slug":"%s-%s%s"%(y["slug"],ms,r),"name":t,"html":h})
    return front,[y for y in years if y["months"] and y["n"]<=b.get("until",99)]
def side(up,on,sub=None):
    """左侧菜单。on=当前书的slug（或home），sub=按年分组的书里当前所在的年（或 index / 前置篇文件名）。"""
    a=lambda href,txt,cur:'<li><a href="%s"%s>%s</a></li>'%(href,' class="on"' if cur else '',txt)
    nav='<li class="top"><a href="%s"%s>总说明</a></li>'%(up+'index.html',' class="on"' if on=='home' else '')
    books=''
    for b in BOOKS:
        base='%stranslations/%s/'%(up,b['slug'])
        if on!=b['slug'] and not os.path.exists(os.path.join(ROOT,'translations',b['slug'],'index.html')): continue   # 还没生成过的书不进菜单；正在生成的这本要算上
        label=b.get('menu',b['zh'])
        if not (b.get('years') or b.get('parts')): books+=a(base+'index.html',label,on==b['slug']); continue
        nav_f=os.path.join(ROOT,'translations',b['slug'],'nav.json')
        items=json.load(open(nav_f,encoding='utf-8'))
        me=on==b['slug']
        sub_html=''.join(a(base+f,t,me and sub==f[:-5]) for f,t in items)
        books+='<li class="grp"><details%s><summary%s>%s</summary><ul>%s</ul></details></li>'%(' open' if me else '',' class="on"' if me else '',label,sub_html)
    key=on+('/'+sub if sub else '')
    return f'<aside class="side" data-on="{key}"><a class="site" href="{up}index.html">{NAME}</a><div class="sub">译文与校字稿存档</div>\n<ul>{nav}</ul><h2>译文</h2><ul>{books}</ul></aside>'
def page(rel,title,body,active,date,sub=None):
    up='../'*rel.count('/')
    return f'''<!DOCTYPE html>
<html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><link rel="stylesheet" href="{up}assets/site.css"></head><body>
{side(up,active,sub)}
<main><div class="wrap">{body}
<footer>最后修订：{date}　·　内容仍在修订，以本站当前版本为准：<a href="{SITE}">{SITE}</a></footer></div></main></body></html>
'''
def restamp(skip):
    """其他书的页面只换左侧菜单，正文和页脚日期不动。"""
    for b in BOOKS:
        if b['slug']==skip: continue
        for f in glob.glob(os.path.join(ROOT,'translations',b['slug'],'*.html')):
            s=open(f,encoding='utf-8').read()
            m=re.search(r'<aside class="side"( data-on="([^"]*)")?>.*?</aside>',s,re.S)
            on,_,sub=(m.group(2) or b['slug']).partition('/')
            t=s[:m.start()]+side('../../',on,sub or None)+s[m.end():]
            if t!=s: open(f,'w',encoding='utf-8').write(t)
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
def build_years(b,data,date):
    base='translations/%s/'%b['slug']; front,years=nikki(b,data)
    nav=[["index.html","总目"]]+[["%02d.html"%(i),b['titles'][k]] for i,(k,h) in enumerate(front)]+[[y["slug"]+".html",y["short"]] for y in years]
    for f in glob.glob(os.path.join(ROOT,base,'*.html')): os.remove(f)   # 网址按年月定，旧页全清再生成
    write(base+'nav.json',json.dumps(nav,ensure_ascii=False))
    P=lambda rel,title,body,sub:write(base+rel,page(base+rel,title,body,b['slug'],date,sub))
    flat=[(y,m) for y in years for m in y["months"]]
    span='%s%s至%s%s'%(flat[0][0]["short"],flat[0][1]["name"],flat[-1][0]["short"],flat[-1][1]["name"])
    toc=''.join('<li><a href="%02d.html"><span>%s</span></a></li>'%(i,b['titles'][k]) for i,(k,h) in enumerate(front))
    for y in years:
        ms=''.join('<a href="%s.html">%s</a>'%(m["slug"],m["name"]) for m in y["months"])
        toc+='<li class="yr"><a href="%s.html"><span>%s</span></a><div class="months">%s</div></li>'%(y["slug"],y["title"],ms)
    P('index.html',b['zh'],f'<h1>{b["full"]}中译</h1><div class="meta">原著：{b["orig"]}<br>已发布：{span}，共 {len(flat)} 个月</div><ol class="toc">{toc}</ol>','index')
    crumb='<a href="index.html">%s</a>'%b['zh']
    for i,(k,h) in enumerate(front):
        ps=h.split('\n\n'); t=b['titles'][k]
        cut=b.get('cut',{}).get(k)
        if cut:
            j=[n for n,p in enumerate(ps) if re.sub(r'<[^>]+>','',p).startswith(cut)]
            assert j,'找不到截断段落：'+cut
            ps=ps[:j[0]]
        if re.sub(r'<[^>]+>','',ps[0]).strip()==t: ps=ps[1:]
        nx='<a href="%s.html">%s%s →</a>'%(flat[0][1]["slug"],flat[0][0]["short"],flat[0][1]["name"])
        P('%02d.html'%i,t+' - '+b['zh'],f'<div class="crumb">{crumb}　/　{t}</div><h1>{t}</h1><article>\n{(chr(10)*2).join(ps)}\n</article><nav class="pn"><span></span>{nx}</nav>','%02d'%i)
    for y in years:
        toc=''.join('<li><a href="%s.html"><span>%s</span></a></li>'%(m["slug"],m["name"]) for m in y["months"])
        P(y["slug"]+'.html',y["short"]+' - '+b['zh'],f'<div class="crumb">{crumb}　/　{y["short"]}</div><h1>{y["title"]}</h1><div class="meta">共 {len(y["months"])} 个月</div><ol class="toc">{toc}</ol>',y["slug"])
    lab=lambda j:flat[j][0]["short"]+flat[j][1]["name"]
    for j,(y,m) in enumerate(flat):
        pv='<a href="%s.html">← %s</a>'%(flat[j-1][1]["slug"],lab(j-1)) if j else '<span></span>'
        nx='<a href="%s.html">%s →</a>'%(flat[j+1][1]["slug"],lab(j+1)) if j+1<len(flat) else '<span></span>'
        body=f'<div class="crumb">{crumb}　/　<a href="{y["slug"]}.html">{y["short"]}</a>　/　{m["name"]}</div><h1>{lab(j)}</h1><article>\n{m["html"]}\n</article><nav class="pn">{pv}{nx}</nav>'
        P(m["slug"]+'.html',lab(j)+' - '+b['zh'],body,y["slug"])
PARTSLUG={'上':'jo','中':'chu','下':'ge'}
PARTRE=re.compile(r'([上中下])篇|第([一二三四五六七八九十]+)[编篇]')
ITEMRE=re.compile(r'（([〇一二三四五六七八九十]+)）|第([一二三四五六七八九十]+)章|([一二三四五六七八九十]+)、')
def cnum(s):
    """一／一〇／二一／五四（逐位写法）或 十二（十进写法）→ 数字"""
    if s and all(c in '〇一二三四五六七八九' for c in s) and len(s)>1: return int(''.join(str('〇一二三四五六七八九'.index(c)) for c in s))
    return num(s)
plain=lambda q:re.sub(r'<[^>]+>','',q).strip()
def firstline(h):
    """首行拆成 (标题, 去掉标题后的正文)。首行末尾的日期去括号加粗、编者注照录，各另起一行。"""
    ps=h.split('\n\n'); t=plain(ps[0]); note=date=''
    m=re.search(r'（(?:编者注|译者注)：[^（）]*）$',t)
    if m: note=m.group(0); t=t[:m.start()].strip()
    m=re.search(r'　((?:明治|庆应|元治|文久|万延|安政|嘉永)\S*年\S*)$',t) or re.search(r'（((?:明治|庆应|元治|文久|万延|安政|嘉永)[^（）]*)）$',t)
    if m: date=m.group(1); t=t[:m.start()].strip()
    add=(['<p><strong>'+date+'</strong></p>'] if date else [])+(['<p>'+note+'</p>'] if note else [])
    return t,'\n\n'.join(add+ps[1:])
def parts(b,data):
    """按篇分组：返回 (目录等前置篇, [篇]）。篇={slug,title,short,items:[{k,slug,title,html}]}。"""
    front=[];ps=[]
    for k in sorted(data,key=int):
        t=data[k]['title']; h=data[k]['html']
        m=PARTRE.match(t)
        if m and b.get('firstline'):   # 篇名写在正文首行，文件里没有别的内容；还没译的篇是空文件，用文件名
            assert len([q for q in h.split('\n\n') if q.strip()])<2,t
            t=plain(h) or t.replace(' ','　'); h=''
        if m and not h.strip():
            if m.group(1): ps.append({"slug":PARTSLUG[m.group(1)],"title":t,"short":m.group(1)+'篇',"items":[]})
            else: ps.append({"slug":"b%02d"%num(m.group(2)),"title":t,"short":m.group(0),"items":[]})
            continue
        if not h.strip(): continue
        if not ps: front.append((k,h)); continue
        if b.get('firstline'): t,h=firstline(h)
        n=ITEMRE.match(t); no=cnum(n.group(1)) if n and n.group(1) else num(n.group(2) or n.group(3)) if n else len(ps[-1]["items"])+1
        ps[-1]["items"].append({"k":k,"slug":"%s-%02d"%(ps[-1]["slug"],no),"title":t,"html":h})
    for i,p in enumerate(ps):
        if i>=b.get('upto',99): p["items"]=[]
    return front,ps
def itembody(p,it):
    pp=it["html"].split('\n\n')
    bare=re.sub(r'^（[〇一二三四五六七八九十]+）','',it["title"])
    if pp and plain(pp[0])==p["title"]: pp=pp[1:]   # 正文首行是编名（每编第一章）
    if pp and plain(pp[0]) in (bare,it["title"]): pp=pp[1:]   # 正文首行是篇题／章题，与页面标题重复
    return pp
def build_parts(b,data,date):
    base='translations/%s/'%b['slug']; front,ps=parts(b,data)
    nav=[["index.html","总目"]]+[["%02d.html"%i,b['titles'].get(k,data[k]['title'])] for i,(k,h) in enumerate(front)]+[[p["slug"]+".html",p["title"]] for p in ps]
    for f in glob.glob(os.path.join(ROOT,base,'*.html')): os.remove(f)
    write(base+'nav.json',json.dumps(nav,ensure_ascii=False))
    P=lambda rel,title,body,sub:write(base+rel,page(base+rel,title,body,b['slug'],date,sub))
    flat=[(p,it) for p in ps for it in p["items"]]
    toc=''.join('<li><a href="%02d.html"><span>%s</span></a></li>'%(i,html.escape(b['titles'].get(k,data[k]['title']))) for i,(k,h) in enumerate(front))
    u=b.get('unit','篇'); cnt=lambda p:'%d %s'%(len(p["items"]),u) if p["items"] else '尚未发布'
    toc+=''.join('<li><a href="%s.html"><span>%s</span><span class="n">%s</span></a></li>'%(p["slug"],html.escape(p["title"]),cnt(p)) for p in ps)
    done=[p for p in ps if p["items"]]
    meta=f'共 {len(flat)} {u}，分{"、".join(p["short"] for p in ps)}' if len(done)==len(ps) else f'已发布：{"、".join(html.escape(b["titles"].get(k,data[k]["title"])) for k,h in front)}及{"、".join(p["short"] for p in done)}（共 {len(flat)} {u}），{"、".join(p["short"] for p in ps if not p["items"])}尚未发布'
    P('index.html',b['zh'],f'<h1>{b["full"]}中译</h1><div class="meta">原著：{b["orig"]}<br>{meta}</div><ol class="toc">{toc}</ol>','index')
    crumb='<a href="index.html">%s</a>'%b['zh']
    for i,(k,h) in enumerate(front):
        t=b['titles'].get(k,data[k]['title']); pp=h.split('\n\n')
        if re.sub(r'<[^>]+>','',pp[0]).strip()==t: pp=pp[1:]
        nx=('<a href="%02d.html">%s →</a>'%(i+1,html.escape(b['titles'].get(front[i+1][0],data[front[i+1][0]]['title']))) if i+1<len(front) else
            '<a href="%s.html">%s →</a>'%(ps[0]["slug"],html.escape(ps[0]["title"])) if ps else '<span></span>')
        pv='<a href="%02d.html">← %s</a>'%(i-1,html.escape(b['titles'].get(front[i-1][0],data[front[i-1][0]]['title']))) if i else '<span></span>'
        P('%02d.html'%i,t+' - '+b['zh'],f'<div class="crumb">{crumb}　/　{html.escape(t)}</div><h1>{html.escape(t)}</h1><article>\n{(chr(10)*2).join(pp)}\n</article><nav class="pn">{pv}{nx}</nav>','%02d'%i)
    for p in ps:
        toc=''.join('<li><a href="%s.html"><span>%s</span></a></li>'%(it["slug"],html.escape(it["title"])) for it in p["items"])
        P(p["slug"]+'.html',p["short"]+' - '+b['zh'],f'<div class="crumb">{crumb}　/　{p["short"]}</div><h1>{html.escape(p["title"])}</h1><div class="meta">{"共 %d %s"%(len(p["items"]),b.get("unit","篇")) if p["items"] else "尚未发布"}</div><ol class="toc">{toc}</ol>',p["slug"])
    def lab(j,cur):
        q,it=flat[j]
        return html.escape(it["title"] if q is cur else q["short"]+'　'+it["title"])
    for j,(p,it) in enumerate(flat):
        pv='<a href="%s.html">← %s</a>'%(flat[j-1][1]["slug"],lab(j-1,p)) if j else '<span></span>'
        nx='<a href="%s.html">%s →</a>'%(flat[j+1][1]["slug"],lab(j+1,p)) if j+1<len(flat) else '<span></span>'
        pp=itembody(p,it)
        n=ITEMRE.match(it["title"]); no=n.group(0).rstrip('、') if n else it["title"]
        body=f'<div class="crumb">{crumb}　/　<a href="{p["slug"]}.html">{p["short"]}</a>　/　{no}</div><h1>{html.escape(it["title"])}</h1><article>\n{(chr(10)*2).join(pp)}\n</article><nav class="pn">{pv}{nx}</nav>'
        P(it["slug"]+'.html',it["title"]+' - '+b['zh'],body,p["slug"])
def update(b,data,date):
    """只换个别页面的正文和页脚日期，返回有变化的文件名。"""
    if b.get('years'):
        front,ys=nikki(b,data); L=[(m["slug"],None,m["html"]) for y in ys for m in y["months"]]
        for k,h in front:
            ps=h.split('\n\n'); cut=b.get('cut',{}).get(k)
            if cut: ps=ps[:[n for n,p in enumerate(ps) if plain(p).startswith(cut)][0]]
            if plain(ps[0])==b['titles'][k]: ps=ps[1:]
            L.append(('%02d'%(int(k)-1),b['titles'][k],'\n\n'.join(ps)))
    elif b.get('parts'):
        front,qs=parts(b,data); L=[(it["slug"],it["title"],'\n\n'.join(itembody(p,it))) for p in qs for it in p["items"]]
        for k,h in front:
            t=b['titles'].get(k,data[k]['title']); pp=h.split('\n\n')
            L.append(('%02d'%(int(k)-1),t,'\n\n'.join(pp[1:] if plain(pp[0])==t else pp)))
    else:
        L=[]
        for k in data:
            t=b['titles'].get(k,data[k]['title']); ps=data[k]['html'].split('\n\n'); h1,ps[0]=head(ps[0],t)
            L.append(('%02d'%int(k),h1 if k not in b['titles'] else t,'\n\n'.join(p for p in ps if p)))
    done=[]
    for slug,t,h in L:
        f=os.path.join(ROOT,'translations',b['slug'],slug+'.html'); s=open(f,encoding='utf-8').read()
        old=re.search(r'<h1>(.*?)</h1>',s).group(1)
        assert t is None or html.escape(t)==old,'标题有变化，改用整本生成：%s → %s'%(old,t)
        i=s.index('<article>\n')+10; j=s.index('\n</article>',i)
        if s[i:j]==h: continue
        s=s[:i]+h+s[j:]; s=re.sub(r'(<footer>最后修订：)[0-9-]+',lambda m:m.group(1)+date,s)
        open(f,'w',encoding='utf-8').write(s); done.append(slug)
    return done
if __name__=='__main__':
    if sys.argv[1]=='--update':
        b=[x for x in BOOKS if x['slug']==sys.argv[2]][0]
        print(b['zh'],update(b,json.load(open(sys.argv[3],encoding='utf-8')),sys.argv[4] if len(sys.argv)>4 else datetime.date.today().isoformat())); sys.exit()
    slug,src=sys.argv[1],sys.argv[2]
    date=sys.argv[3] if len(sys.argv)>3 else datetime.date.today().isoformat()
    b=[x for x in BOOKS if x['slug']==slug][0]
    (build_years if b.get('years') else build_parts if b.get('parts') else build_book)(b,json.load(open(src,encoding='utf-8')),date)
    restamp(slug)
    A,B='<!-- 总说明：从这一行往下可以直接改 -->','<!-- 总说明到此为止 -->'
    old=open(os.path.join(ROOT,'index.html'),encoding='utf-8').read()
    home=A+old.split(A)[1].split(B)[0]+B   # 保留 index.html 里手改过的总说明
    write('index.html',page('index.html',NAME,home,'home',date))
