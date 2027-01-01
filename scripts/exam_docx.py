"""试卷 Word 生成小工具（只用标准库；插图用 node 的 sharp 把 SVG 转 PNG）。被 final-review.py 引用。
行内标记：$...$ 数学（{a/b} 分数、^2 或 ^{..} 乘方、|..| 绝对值、字母自动斜体）；__ 填空横线；**粗体**。"""
import re, zipfile, subprocess, json, os, tempfile, struct
from xml.sax.saxutils import escape
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W=10206  # 版心宽（twips）：A4 11906 − 左右边距 850×2
TNR='w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="SimSun"'
def rp(sz=21,b=False,i=False,col=None,fonts=TNR,u=False):
    return f'<w:rPr><w:rFonts {fonts}/>'+('<w:b/>' if b else '')+('<w:i/>' if i else '')+(f'<w:color w:val="{col}"/>' if col else '')+f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'+('<w:u w:val="single"/>' if u else '')+'</w:rPr>'
def R(t,**k): return f'<w:r>{rp(**k)}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
def omml(s,sz=21,col=None):
    rr=f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:eastAsia="SimSun"/>'+(f'<w:color w:val="{col}"/>' if col else '')+f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
    ctl=f'<m:ctrlPr>{rr}</m:ctrlPr>'
    def run(t):
        st='' if re.fullmatch(r'[A-Za-z]+',t) else '<m:rPr><m:sty m:val="p"/></m:rPr>'
        return f'<m:r>{st}{rr}<m:t xml:space="preserve">{escape(t)}</m:t></m:r>'
    pos=0
    def seq(end):
        nonlocal pos; out=[]
        while pos<len(s) and s[pos] not in end:
            c=s[pos]
            if c=='{':
                pos+=1; n=seq('/'); pos+=1; d=seq('}'); pos+=1
                out.append(f'<m:f><m:fPr>{ctl}</m:fPr><m:num>{n}</m:num><m:den>{d}</m:den></m:f>')
            elif c in '([|':
                e={'(':')','[':']','|':'|'}[c]; pos+=1; n=seq(e); pos+=1
                out.append(f'<m:d><m:dPr><m:begChr m:val="{c}"/><m:endChr m:val="{e}"/>{ctl}</m:dPr><m:e>{n}</m:e></m:d>')
            elif c=='^':
                pos+=1
                if s[pos]=='{': pos+=1; p=seq('}'); pos+=1
                else: p=run(s[pos]); pos+=1
                b=out.pop(); out.append(f'<m:sSup><m:sSupPr>{ctl}</m:sSupPr><m:e>{b}</m:e><m:sup>{p}</m:sup></m:sSup>')
            else:
                m=re.match(r'\d+(\.\d+)?|[A-Za-z]|[^\dA-Za-z{(\[|^/})\]]+',s[pos:]); assert m,(s,pos)
                pos+=len(m[0]); out.append(run(m[0]))
        return ''.join(out)
    r=seq(''); assert pos==len(s),(s,pos)
    return f'<m:oMath>{r}</m:oMath>'
def math(s,sz,col=None,b=False):
    if re.search(r'[{^]',s):
        if s[0]=='=': return R('= ',sz=sz,col=col)+math(s[1:],sz,col,b)
        return omml(s[:-1],sz,col)+R(s[-1],sz=sz,col=col) if s[-1] in '=' else omml(s,sz,col)
    return ''.join(R(t,sz=sz,col=col,b=b,i=bool(re.fullmatch(r'[A-Za-z]+',t))) for t in re.findall(r'[A-Za-z]+|[^A-Za-z]+',s))
def rich(s,sz=21,col=None,b=False):
    out=''
    for p in re.split(r'(\$[^$]+\$|\*\*[^*]+\*\*|_{2,})',s):
        if not p: continue
        if p[0]=='$': out+=math(p[1:-1],sz,col,b)
        elif p[:2]=='**': out+=rich(p[2:-2],sz,col,True)
        elif p[:2]=='__': out+=R('_'*int(len(p)*1.5),sz=sz)
        else: out+=R(p,sz=sz,col=col,b=b)
    return out
def P(c,before=0,after=40,jc=None,ind=0,hang=0,tabs=(),line=300,exact=False,keep=False,brk=False,style=None):
    return ('<w:p><w:pPr>'+(f'<w:pStyle w:val="{style}"/>' if style else '')+('<w:keepNext/>' if keep else '')+('<w:pageBreakBefore/>' if brk else '')
     +('<w:tabs>'+''.join(f'<w:tab w:val="left" w:pos="{t}"/>' for t in tabs)+'</w:tabs>' if tabs else '')
     +f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="{"exact" if exact else "auto"}"/>'
     +(f'<w:ind w:left="{ind}"'+(f' w:hanging="{hang}"' if hang else '')+'/>' if ind else '')+(f'<w:jc w:val="{jc}"/>' if jc else '')+f'</w:pPr>{c}</w:p>')
def gap(tw): return P('',after=0,line=tw,exact=True)
RPD=rp(21).replace('</w:rPr>','<w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr>')
TAB='<w:r><w:tab/></w:r>'
def TC(c,w,va='top',shade=None):
    return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>'+(f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else '')+f'<w:vAlign w:val="{va}"/></w:tcPr>{c}</w:tc>'
def TBL(rows,ws,grid=False,h=None,jc=None,hdr=False):
    b=''.join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="000000"/>' for x in('top','left','bottom','right','insideH','insideV')) if grid else ''
    return (f'<w:tbl><w:tblPr><w:tblW w:w="{sum(ws)}" w:type="dxa"/>'+(f'<w:jc w:val="{jc}"/>' if jc else '')+(f'<w:tblBorders>{b}</w:tblBorders>' if grid else '')
     +'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="60" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'+''.join(f'<w:gridCol w:w="{w}"/>' for w in ws)+'</w:tblGrid>'
     +''.join('<w:tr><w:trPr><w:cantSplit/>'+(f'<w:trHeight w:val="{h}" w:hRule="atLeast"/>' if h else '')+('<w:tblHeader/>' if hdr and n==0 else '')+'</w:trPr>'+''.join(r)+'</w:tr>' for n,r in enumerate(rows))+'</w:tbl>')
# ---------- 插图 ----------
class Doc:
    def __init__(s): s.imgs=[]
    def img(s,svg,wpt,alt=''):
        w,h=map(float,re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"',svg).groups()); n=len(s.imgs)+1; s.imgs.append(svg)
        cx,cy=int(wpt*12700),int(wpt*12700*h/w)
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="图{n}" descr="{escape(alt)}"/>'
         f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="f{n}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
         f'<pic:blipFill><a:blip r:embed="img{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
    def save(s,path,body,title,foot):
        O='http://schemas.openxmlformats.org/'; X='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        NS=f'xmlns:w="{O}wordprocessingml/2006/main" xmlns:m="{O}officeDocument/2006/math" xmlns:r="{O}officeDocument/2006/relationships" xmlns:wp="{O}drawingml/2006/wordprocessingDrawing" xmlns:a="{O}drawingml/2006/main" xmlns:pic="{O}drawingml/2006/picture"'
        fld=lambda n:f'<w:r>{rp(18)}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rp(18)}<w:instrText xml:space="preserve"> {n} </w:instrText></w:r><w:r>{rp(18)}<w:fldChar w:fldCharType="separate"/></w:r>{R("4",sz=18)}<w:r>{rp(18)}<w:fldChar w:fldCharType="end"/></w:r>'
        rel=lambda i,t,tg:f'<Relationship Id="{i}" Type="{O}officeDocument/2006/relationships/{t}" Target="{tg}"/>'
        ct='application/vnd.openxmlformats-officedocument.wordprocessingml.'
        f={'[Content_Types].xml':f'{X}<Types xmlns="{O}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="{ct}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{ct}styles+xml"/><Override PartName="/word/footer1.xml" ContentType="{ct}footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
         '_rels/.rels':f'{X}<Relationships xmlns="{O}package/2006/relationships">{rel("rId1","officeDocument","word/document.xml")}<Relationship Id="rId2" Type="{O}package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
         'word/_rels/document.xml.rels':f'{X}<Relationships xmlns="{O}package/2006/relationships">{rel("rId1","styles","styles.xml")}{rel("rId2","footer","footer1.xml")}'+''.join(rel(f'img{i+1}','image',f'media/f{i+1}.png') for i in range(len(s.imgs)))+'</Relationships>',
         'docProps/core.xml':f'{X}<cp:coreProperties xmlns:cp="{O}package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title></cp:coreProperties>',
         'word/styles.xml':f'{X}<w:styles {NS}><w:docDefaults><w:rPrDefault>{RPD}</w:rPrDefault><w:pPrDefault/></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style></w:styles>',
         'word/footer1.xml':f'{X}<w:ftr {NS}>{P(R(foot+"　第 ",sz=18)+fld("PAGE")+R(" 页　共 ",sz=18)+fld("NUMPAGES")+R(" 页",sz=18),jc="center",after=0,line=240)}</w:ftr>',
         'word/document.xml':f'{X}<w:document {NS}><w:body>{body}<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="850" w:right="850" w:bottom="850" w:left="850" w:header="450" w:footer="450" w:gutter="0"/></w:sectPr></w:body></w:document>'}
        with tempfile.TemporaryDirectory() as d:
            if s.imgs:
                json.dump(s.imgs,open(d+'/s.json','w'))
                js="const sh=require(process.argv[1]),fs=require('fs'),d=process.argv[2];(async()=>{const a=JSON.parse(fs.readFileSync(d+'/s.json'));for(let i=0;i<a.length;i++)await sh(Buffer.from(a[i]),{density:288}).flatten({background:'#fff'}).png().toFile(d+'/f'+(i+1)+'.png')})()"
                subprocess.run(['node','-e',js,ROOT+'/node_modules/sharp',d],check=True)
            with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
                for k,v in f.items(): z.writestr(k,v)
                for i in range(len(s.imgs)): z.write(f'{d}/f{i+1}.png',f'word/media/f{i+1}.png')
# ---------- SVG 画图 ----------
from math import cos,sin,radians
def svg(w,h,c): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><g fill="none" stroke="#000" stroke-width="1.3">{c}</g></svg>'
def ln(a,b,c,d,x=''): return f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" {x}/>'
def tx(x,y,t,sz=14,it=True): return f'<text x="{x:.1f}" y="{y:.1f}" font-family="Liberation Serif,Times New Roman,Noto Serif CJK SC,Noto Sans CJK SC,serif" font-size="{sz}" {"font-style=%sitalic%s"%(chr(34),chr(34)) if it else ""} text-anchor="middle" fill="#000" stroke="none">{t}</text>'
def pt(o,a,r): return o[0]+r*cos(radians(a)),o[1]-r*sin(radians(a))
def rays(o,rs,lo=(0,15),L=80):
    """rs: [(标签, 角度, 长度?)]"""
    c=''
    for r in rs:
        l,a=r[:2]; n=r[2] if len(r)>2 else L; x,y=pt(o,a,n); c+=ln(*o,x,y); x,y=pt(o,a,n+10); c+=tx(x,y+5,l)
    return c+tx(o[0]+lo[0],o[1]+lo[1],'O')
def arc(o,r,a,b,x=''):
    p=pt(o,a,r); q=pt(o,b,r); return f'<path d="M{p[0]:.1f} {p[1]:.1f}A{r} {r} 0 {int(b-a>180)} 0 {q[0]:.1f} {q[1]:.1f}" {x}/>'
def sq(o,a,s=9):
    p,q,r=pt(o,a,s),pt(o,a+45,s*1.414),pt(o,a+90,s); return f'<path d="M{p[0]:.1f} {p[1]:.1f}L{q[0]:.1f} {q[1]:.1f}L{r[0]:.1f} {r[1]:.1f}"/>'
def clock(o,r,hh=None,mm=None):
    c=f'<circle cx="{o[0]}" cy="{o[1]}" r="{r}"/>'
    for k in range(12): p,q=pt(o,k*30,r),pt(o,k*30,r-(7 if k%3==0 else 4)); c+=ln(*p,*q)
    if hh is not None: c+=ln(*o,*pt(o,90-hh,r*.5),'stroke-width="2.4"')+ln(*o,*pt(o,90-mm,r*.78))
    return c
