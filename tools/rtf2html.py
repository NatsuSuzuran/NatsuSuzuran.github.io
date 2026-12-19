import re,sys,os,json,html
D=sys.argv[1]  # Scrivener 同步文件的 Draft 目录
tok=re.compile(r"\\([a-z]+)(-?\d+)? ?|\\'([0-9a-fA-F]{2})|\\([^a-z])|([{}])|([^\\{}]+)",re.S)
SKIP={'fonttbl','colortbl','header','footer','stylesheet','info'}
def conv(path):
    s=open(path,encoding='latin-1').read()
    paras=[];cur=[]  # cur: list of (text,bold,ital)
    stack=[];st={'b':0,'i':0,'skip':0};uskip=0;uc=1
    def add(t):
        if st['skip'] or not t:return
        cur.append((t,st['b'],st['i']))
    for m in tok.finditer(s):
        w,n,hx,sym,br,txt=m.groups()
        if br=='{': stack.append(dict(st)); continue
        if br=='}': st=stack.pop(); continue
        if w:
            if w in SKIP: st['skip']=1
            elif w=='u':
                c=int(n); c+=65536 if c<0 else 0; add(chr(c)); uskip=uc
            elif w=='uc': uc=int(n)
            elif w=='par': paras.append(cur); cur=[]
            elif w=='line': add('\n')
            elif w=='emdash': add('—')
            elif w=='endash': add('–')
            elif w=='tab': add('\t')
            elif w=='b': st['b']=0 if n=='0' else 1
            elif w=='i': st['i']=0 if n=='0' else 1
            elif w=='plain': st['b']=st['i']=0
            continue
        if hx:
            if uskip: uskip-=1
            else: add(bytes([int(hx,16)]).decode('cp1252','replace'))
            continue
        if sym:
            if sym in '\\{}': add(sym)
            elif sym=='~': add('\u00a0')
            elif sym=='*': st['skip']=1
            continue
        if txt:
            t=txt.replace('\r','').replace('\n','')
            if uskip and t: t=t[uskip:]; uskip=0
            add(t)
    if cur: paras.append(cur)
    out=[]
    for p in paras:
        # merge runs
        runs=[]
        for t,b,i in p:
            if runs and runs[-1][1:]==(b,i): runs[-1]=(runs[-1][0]+t,b,i)
            else: runs.append((t,b,i))
        if not ''.join(r[0] for r in runs).strip(): continue
        h=''
        for t,b,i in runs:
            e=html.escape(t,quote=False).replace('\n','<br />')
            if not t.strip(): h+=e; continue
            if i: e='<em>'+e+'</em>'
            if b: e='<strong>'+e+'</strong>'
            h+=e
        out.append('<p>'+h+'</p>')
    return '\n\n'.join(out)
res={}
for f in os.listdir(D):
    m=re.match(r'(\d+) (.*) \[\d+\]\.rtf$',f)
    res[int(m.group(1))]={'title':m.group(2),'html':conv(os.path.join(D,f))}
json.dump(res,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False)
tot=0
for k in sorted(res):
    h=res[k]['html']; tot+=len(h)
    print(k,res[k]['title'],len(h),h.count('<p>'),h.count('<strong>'),h.count('<em>'),h.count('<br />'),'?' in h and h.count('?'))
print(tot)
