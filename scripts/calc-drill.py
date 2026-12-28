#!/usr/bin/env python3
"""计算综合训练 Word 生成器（第二、三套）。用法：python3 scripts/calc-drill.py
先逐行验算全部题目，再生成 print/*.docx。只用标准库。"""
import re, sys, zipfile, datetime
from fractions import Fraction as F
from xml.sax.saxutils import escape
import os
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'print','')
# ---------- 题目数据：{a/b} 分数, 2{1/4} 带分数, ^2 乘方, |..| 绝对值 ----------
Q2=[
dict(k='r',q='−5^2 ÷ {5/2} × (−{1/5})^2 + 1 + (−0.4)',s=['= −25 × {2/5} × {1/25} + 0.6','= −{2/5} + 0.6','= 0.2'],a='0.2',t='−5² = −25，(−1/5)² = 1/25。一个负号在括号外，一个在括号里。',c='A',h=['−5^2','(−{1/5})^2']),
dict(k='r',q='−2^2 − (−{1/3}) + (−1)^5 + |1 − 1{2/3}|',s=['= −4 + {1/3} − 1 + {2/3}','= −4 − 1 + 1','= −4'],a='−4',t='先逐个转换，再把 1/3 和 2/3 凑成 1。',c='A',h=['−2^2','(−1)^5','|1 − 1{2/3}|']),
dict(k='r',q='[(1{1/2})^2 × {8/9} − |−2^2 − 3|] ÷ (−0.5)^2',s=['= [{9/4} × {8/9} − |−4 − 3|] ÷ {1/4}','= [2 − 7] × 4','= −5 × 4','= −20'],a='−20',t='|−4 − 3| = |−7| = 7，绝对值去掉后是正数。',c='A',h=['|−2^2 − 3|','(−0.5)^2']),
dict(k='r',q='2.5 × (−7) − 2{1/2} × (−13) + (−{5/2}) × 4',s=['= {5/2} × (−7) − {5/2} × (−13) + {5/2} × (−4)','= {5/2} × (−7 + 13 − 4)','= {5/2} × 2','= 5'],a='5',t='三项都写成 5/2 × 某数再提取，中间一项变成 +13。',c='F',ht='先填：都写成 5/2 × 某数：____、____、____'),
dict(k='r',q='5 ÷ ({1/2} − {4/3}) + (−2)^3',s=['= 5 ÷ (−{5/6}) + (−8)','= 5 × (−{6/5}) − 8','= −6 − 8','= −14'],a='−14',t='除法没有分配律，必须先把括号里算成一个数，再取倒数。',c='F',h=['{1/2} − {4/3}','(−2)^3']),
dict(k='r',q='−1^4 − [2 − (−3)^2] × {1/7} ÷ (−0.5)^2',s=['= −1 − [2 − 9] × {1/7} ÷ {1/4}','= −1 + 7 × {1/7} × 4','= −1 + 4','= 3'],a='3',t='−1⁴ = −1；减去 −7 变成 +7。',c='A',h=['−1^4','2 − (−3)^2','(−0.5)^2']),
dict(k='a',q='2(4x^2 − 3xy) − 4(2x^2 − xy + 1)',s=['= 8x^2 − 6xy − 8x^2 + 4xy − 4','= −2xy − 4'],a='−2xy − 4',t='−4 要乘括号里的三项，最后一项 −4 × 1 别漏。',c='A',h=['−4 × (−xy)','−4 × 1']),
dict(k='a',q='6a − [2a − 3(2 − a) + 4]',s=['= 6a − [2a − 6 + 3a + 4]','= 6a − [5a − 2]','= 6a − 5a + 2','= a + 2'],a='a + 2',t='一行只去一层括号；中括号前是减号，−2 出来变 +2。',c='A',h=['−3 × 2','−3 × (−a)']),
dict(k='a',q='{3x + 1/4} − {x − 2/6}',s=['= {3(3x + 1) − 2(x − 2)/12}','= {9x + 3 − 2x + 4/12}','= {7x + 7/12}'],a='{7x + 7/12}',t='代数式只能通分，分母要保留；−2 × (−2) = +4。',c='E',ht='提示：这不是方程，结果的分母是 ____'),
dict(k='a',pre='先化简，再求值：',q='3(a^2 − 2ab) − [5a^2 − 2(ab − b^2)]',post='其中 a = −2，b = {1/2}',ab=('−2','{1/2}'),s=['= 3a^2 − 6ab − [5a^2 − 2ab + 2b^2]','= 3a^2 − 6ab − 5a^2 + 2ab − 2b^2','= −2a^2 − 4ab − 2b^2'],
  s2=['当 a = −2，b = {1/2} 时，','原式 = −2 × (−2)^2 − 4 × (−2) × {1/2} − 2 × ({1/2})^2','= −8 + 4 − {1/2}','= −4{1/2}'],a='−4{1/2}',t='负数代入要加括号；−2a² 是先平方再乘 −2。',c='A',h=['a^2','−2a^2']),
dict(k='e',q='3(x − 2) − 5x = 4(3x − 2)',s=['3x − 6 − 5x = 12x − 8','3x − 5x − 12x = −8 + 6','−14x = −2','x = (−2) ÷ (−14)'],a='{1/7}',v='−{44/7}',t='−2 除以 −14 是 1/7，不是 7。',c='B'),
dict(k='e',q='{1/2}(4x + 6) = {1/5}(25x − 10) + 8',s=['2x + 3 = 5x − 2 + 8','2x − 5x = −2 + 8 − 3','−3x = 3','x = 3 ÷ (−3)'],a='−1',v='1',t='+3 移到右边变 −3；−2 和 +8 没移动，不变号。',c='C'),
dict(k='e',q='{x + 3/2} − {2x − 1/3} = 1',s=['3(x + 3) − 2(2x − 1) = 6','3x + 9 − 4x + 2 = 6','3x − 4x = 6 − 9 − 2','−x = −5','x = (−5) ÷ (−1)'],a='5',v='1',t='右边的 1 也要乘 6；−x = −5 还没做完，要再除以 −1。',c='C'),
dict(k='e',q='{x − 1/4} − 1 = {2x + 1/6} − {4x + 3/3}',s=['3(x − 1) − 12 = 2(2x + 1) − 4(4x + 3)','3x − 3 − 12 = 4x + 2 − 16x − 12','3x − 4x + 16x = 2 − 12 + 3 + 12','15x = 5','x = 5 ÷ 15'],a='{1/3}',v='−{7/6}',t='5 ÷ 15 = 1/3，不是 3。',c='B'),
dict(k='e',q='{x + 3/0.5} − {x − 1/0.2} = 12.2',s=['2(x + 3) − 5(x − 1) = 12.2','2x + 6 − 5x + 5 = 12.2','2x − 5x = 12.2 − 6 − 5','−3x = 1.2','x = 1.2 ÷ (−3)'],a='−0.4',v='12.2',t='小数分母化整数时，右边的 12.2 不变。',c='B'),
dict(k='e',q='{0.2x + 0.1/0.3} − {5x − 1/6} = {0.03x + 0.01/0.02} − 1',s=['{2x + 1/3} − {5x − 1/6} = {3x + 1/2} − 1','2(2x + 1) − (5x − 1) = 3(3x + 1) − 6','4x + 2 − 5x + 1 = 9x + 3 − 6','4x − 5x − 9x = 3 − 6 − 2 − 1','−10x = −6','x = (−6) ÷ (−10)'],a='{3/5}',v='{2/5}',t='化整数分母时 1 不变；去分母时 1 要乘 6。两步分开写。',c='B'),
dict(k='d',q='90° − 35°48′26″',s=['= 89°59′60″ − 35°48′26″','= 54°11′34″'],a='54°11′34″',t='估一下：90 − 36 = 54，结果合理。',c='D',ht='先填：90° = 89°____′____″'),
dict(k='d',q='180° − 41°36′ × 3',s=['= 180° − 123°108′','= 180° − 124°48′','= 179°60′ − 124°48′','= 55°12′'],a='55°12′',t='先乘后减；108′ = 1°48′。',c='D',ht='先填：41°36′ × 3 = ____°____′'),
dict(k='n',pre='规定一种新运算：',q='a※b = −b^2 + |a − 2b|',post='计算：[(−3)※2] − [{1/2}※(−1)]',s=[],s2=['(−3)※2 = −2^2 + |−3 − 2 × 2|','= −4 + 7 = 3','{1/2}※(−1) = −(−1)^2 + |{1/2} − 2 × (−1)|','= −1 + {5/2} = {3/2}','原式 = 3 − {3/2} = 1{1/2}'],a='1{1/2}',t='看清平方的是 b，不是 a；负数代入加括号。',c='A',h=['−2^2','−(−1)^2']),
dict(k='w',pre='当 x 为何值时，代数式',q='{3x + 1/2}',post='的值比 {5x − 3/4} 的值大 2？',s=['{3x + 1/2} = {5x − 3/4} + 2','2(3x + 1) = 5x − 3 + 8','6x + 2 = 5x − 3 + 8','6x − 5x = −3 + 8 − 2'],a='3',v='5',t='“比它大 2”就是等于它加 2；去分母时 2 要乘 4。',c='C',ht='先列方程：__________ = __________'),
]
Q3=[
dict(k='r',q='−6^2 ÷ (−{3/2})^2 × {1/8} + 3.5 ÷ (−0.5)',s=['= −36 × {4/9} × {1/8} − 7','= −2 − 7','= −9'],a='−9',t='(−3/2)² = 9/4，除以它就是乘 4/9。',c='A'),
dict(k='r',q='−(−3)^2 − |−2^3 + 5| × (−{1/3})',s=['= −9 − |−8 + 5| × (−{1/3})','= −9 − 3 × (−{1/3})','= −9 + 1','= −8'],a='−8',t='|−8 + 5| = |−3| = 3；先乘后减。',c='A'),
dict(k='r',q='[1{1/4} − (−0.5)^2 × |−4^2 + 6|] ÷ (−{5/8})',s=['= [{5/4} − {1/4} × |−16 + 6|] × (−{8/5})','= [{5/4} − {5/2}] × (−{8/5})','= −{5/4} × (−{8/5})','= 2'],a='2',t='−4² = −16；|−10| = 10。',c='A'),
dict(k='r',q='−7.4 + 3{5/6} − (2.6 − 1{2/3})',s=['= −7.4 + 3{5/6} − 2.6 + 1{2/3}','= (−7.4 − 2.6) + (3{5/6} + 1{4/6})','= −10 + 5{1/2}','= −4{1/2}'],a='−4{1/2}',t='括号前是减号，−1⅔ 出来变 +1⅔；小数、分数分别凑整。',c='F'),
dict(k='r',q='(−99{17/18}) × 9',s=['= (−100 + {1/18}) × 9','= −900 + {1/2}','= −899{1/2}'],a='−899{1/2}',t='−99 又 17/18 = −100 + 1/18，不是 −100 − 1/18。',c='F'),
dict(k='r',q='−1^8 + {5/6} ÷ ({1/4} − {2/3}) × (−2)^3',s=['= −1 + {5/6} ÷ (−{5/12}) × (−8)','= −1 + {5/6} × (−{12/5}) × (−8)','= −1 + 16','= 15'],a='15',t='先算括号；乘除从左往右；两个负数相乘得正。',c='F'),
dict(k='a',q='−(3x^2 − 5xy) + 2(x^2 − 2xy + 3)',s=['= −3x^2 + 5xy + 2x^2 − 4xy + 6','= −x^2 + xy + 6'],a='−x^2 + xy + 6',t='括号前只有负号，里面每一项都变号。',c='A'),
dict(k='a',q='2a − 3[a − 2(a − 1)] − (5 − a)',s=['= 2a − 3[a − 2a + 2] − 5 + a','= 2a − 3[−a + 2] − 5 + a','= 2a + 3a − 6 − 5 + a','= 6a − 11'],a='6a − 11',t='中括号里先合并成 −a + 2，再乘 −3。',c='A'),
dict(k='a',q='x − {x − 1/2} + {2x + 3/5}',s=['= {10x − 5(x − 1) + 2(2x + 3)/10}','= {10x − 5x + 5 + 4x + 6/10}','= {9x + 11/10}'],a='{9x + 11/10}',t='单独的 x 通分后是 10x；分母 10 要保留。',c='E'),
dict(k='a',pre='先化简，再求值：',q='4(a^2 − ab + 1) − [5a^2 + 2(b^2 − ab)]',post='其中 a = −4，b = −{1/2}',ab=('−4','−{1/2}'),s=['= 4a^2 − 4ab + 4 − [5a^2 + 2b^2 − 2ab]','= 4a^2 − 4ab + 4 − 5a^2 − 2b^2 + 2ab','= −a^2 − 2ab − 2b^2 + 4'],
  s2=['当 a = −4，b = −{1/2} 时，','原式 = −(−4)^2 − 2 × (−4) × (−{1/2}) − 2 × (−{1/2})^2 + 4','= −16 − 4 − {1/2} + 4','= −16{1/2}'],a='−16{1/2}',t='a、b 都是负数，都要加括号：−(−4)² = −16，−2ab = −4。',c='A'),
dict(k='e',q='5 − 2(3x − 4) = 9x − (x + 8)',s=['5 − 6x + 8 = 9x − x − 8','−6x − 9x + x = −8 − 5 − 8','−14x = −21','x = (−21) ÷ (−14)'],a='{3/2}',v='4',t='−2 × (−4) = +8；移动的 4 项都要变号。',c='C'),
dict(k='e',q='{2/3}(6x − 9) = {3/4}(16x + 4) − 5',s=['4x − 6 = 12x + 3 − 5','4x − 12x = 3 − 5 + 6','−8x = 4','x = 4 ÷ (−8)'],a='−{1/2}',v='−8',t='4 ÷ (−8) = −1/2，不是 −2。',c='B'),
dict(k='e',q='2 − {x − 1/6} = x − {3x − 2/4}',s=['24 − 2(x − 1) = 12x − 3(3x − 2)','24 − 2x + 2 = 12x − 9x + 6','−2x − 12x + 9x = 6 − 24 − 2','−5x = −20','x = (−20) ÷ (−5)'],a='4',v='{3/2}',t='2 和单独的 x 都要乘 12；去括号后 −2 × (−1) = +2。',c='C'),
dict(k='e',q='{3x − 2/4} − {5x + 1/6} = {x − 1/3}',s=['3(3x − 2) − 2(5x + 1) = 4(x − 1)','9x − 6 − 10x − 2 = 4x − 4','9x − 10x − 4x = −4 + 6 + 2','−5x = 4','x = 4 ÷ (−5)'],a='−{4/5}',v='−{3/5}',t='x 前面的 −5 做分母，答案是 −4/5。',c='B'),
dict(k='e',q='{x − 1/0.5} − {x + 2/0.1} = −20.4',s=['2(x − 1) − 10(x + 2) = −20.4','2x − 2 − 10x − 20 = −20.4','2x − 10x = −20.4 + 2 + 20','−8x = 1.6','x = 1.6 ÷ (−8)'],a='−0.2',v='−20.4',t='1.6 ÷ (−8) = −0.2，不是 −5。',c='B'),
dict(k='e',q='{0.4x − 0.3/0.5} − {x + 2/3} = {0.02x − 0.01/0.03} − 1',s=['{4x − 3/5} − {x + 2/3} = {2x − 1/3} − 1','3(4x − 3) − 5(x + 2) = 5(2x − 1) − 15','12x − 9 − 5x − 10 = 10x − 5 − 15','12x − 5x − 10x = −5 − 15 + 9 + 10','−3x = −1','x = (−1) ÷ (−3)'],a='{1/3}',v='−{10/9}',t='先化整数分母（1 不变），再去分母（1 要乘 15）。',c='B'),
dict(k='d',q='(90° − 26°39′) × 2',s=['= (89°60′ − 26°39′) × 2','= 63°21′ × 2','= 126°42′'],a='126°42′',t='89 − 26 = 63，个位和十位都要核对一遍。',c='D'),
dict(k='d',q='180° − 75°24′36″ − 48°50′45″',s=['= 180° − (75°24′36″ + 48°50′45″)','= 180° − 124°15′21″','= 179°59′60″ − 124°15′21″','= 55°44′39″'],a='55°44′39″',t='两个减数先加起来：36″ + 45″ = 1′21″，再进到分。',c='D'),
dict(k='z',pre='已知',q='|x + 2| + (y − {1/2})^2 = 0',post='求 −x^2 − 2xy + y^2 的值。',s=[],s2=['x + 2 = 0，y − {1/2} = 0','x = −2，y = {1/2}','原式 = −(−2)^2 − 2 × (−2) × {1/2} + ({1/2})^2','= −4 + 2 + {1/4}','= −1{3/4}'],a='−1{3/4}',t='绝对值和平方都不小于 0，加起来等于 0，说明两个都是 0。',c='A'),
dict(k='w',var='m',pre='已知关于 x 的方程',q='5x − 2m = 3(x − 2)',post='的解是 x = −4，求 m 的值。',s=['5 × (−4) − 2m = 3 × (−4 − 2)','−20 − 2m = −18','−2m = −18 + 20','−2m = 2','m = 2 ÷ (−2)'],a='−1',v='−18',t='把 x = −4 代进去，就变成关于 m 的方程；代入负数加括号。',c='C'),
]
CAT={'A':'符号/平方/绝对值','B':'系数化为 1','C':'移项变号','D':'加减与估算','E':'概念区分','F':'运算顺序与简算'}
# ---------- 验算 ----------
def py(s):
    s=s.replace('−','-').replace('×','*').replace('÷','/').replace(' ','')
    def fr(m):
        i=m.group(2).rfind('/'); b='((%s)/(%s))'%(m.group(2)[:i],m.group(2)[i+1:])
        return '(%s+%s)'%(m.group(1),b) if m.group(1) else b
    s=re.sub(r'(\d*)\{([^{}]*)\}',fr,s)
    s=re.sub(r'\|([^|]*)\|',r'abs(\1)',s).replace('[','(').replace(']',')')
    s=re.sub(r'(?<![A-Za-z])(\d+(?:\.\d+)?)',r"F('\1')",s)
    s=re.sub(r'\^F\(\'(\d+)\'\)',r'**\1',s)
    s=s.replace('abs','@')
    s=re.sub(r"(?<=[\)xyabm])(?=[xyabm(F])(?<!F)",'*',s)
    s=re.sub(r"\)(?=F)",')*',s)
    return s.replace('@','abs')
def ev(s,**v):
    return eval(py(s),{'F':F,'abs':abs,**v})
def dms(s):
    f=lambda m:'(%s)'%(int(m[1])*3600+int(m[2] or 0)*60+int(m[3] or 0))
    return eval(re.sub(r'(\d+)°(?:(\d+)′)?(?:(\d+)″)?',f,s).replace('−','-').replace('×','*'))
def check(Q):
    for i,q in enumerate(Q,1):
        st=[x.lstrip('= ') for x in q['s']]; k=q['k']
        if k=='r':
            vals=[ev(x) for x in [q['q']]+st+[q['a']]]; assert len(set(vals))==1,(i,vals)
        elif k=='a':
            for v in [dict(x=F(3,7),y=F(-5),a=F(2,3),b=F(-7)),dict(x=F(-4),y=F(1,9),a=F(-5),b=F(3,8))]:
                vals=[ev(x,**v) for x in [q['q']]+st]; assert len(set(vals))==1,(i,vals)
            if 's2' in q: 
                A,B=map(ev,q['ab']); r=ev(q['q'],a=A,b=B); assert all(ev(x.replace('原式 =','').lstrip('= '))==r for x in q['s2'][1:]) and ev(q['a'])==r,(i,r)
            else: assert ev(q['a'],**v)==vals[0]
        elif k in'ew':
            x=ev(q['a']); vr=q.get('var','x')
            for l in ([q['q']] if k=='e' else [])+st:
                L,R=l.split(' = '); assert ev(L,**{vr:x})==ev(R,**{vr:x}),(i,l)
                if vr in L+R:
                    assert ev(L,**{vr:x+1})!=ev(R,**{vr:x+1}),(i,l)
            L,R=(q['q'] if k=='e' else st[0]).split(' = '); assert ev(L,**{vr:x})==ev(R,**{vr:x})==ev(q['v']),(i,'v',ev(L,**{vr:x}))
        elif k=='d':
            vals=[dms(x) for x in [q['q']]+st+[q['a']]]; assert len(set(vals))==1,(i,vals)
        elif k=='n':
            g=lambda a,b:-b*b+abs(a-2*b)
            assert g(F(-3),F(2))==3==ev('−2^2 + |−3 − 2 × 2|')==ev('−4 + 7')
            assert g(F(1,2),F(-1))==F(3,2)==ev('−(−1)^2 + |{1/2} − 2 × (−1)|')==ev('−1 + {5/2}') and 3-F(3,2)==ev(q['a'])==ev('3 − {3/2}')
        elif k=='z':
            A,B=F(-2),F(1,2); assert ev('|x + 2| + (y − {1/2})^2',x=A,y=B)==0
            assert all(ev(l.replace('原式','').lstrip('= '))==ev('−x^2 − 2xy + y^2',x=A,y=B)==ev(q['a']) for l in q['s2'][2:])
        else: raise SystemExit(k)
        if k=='w' and vr=='m': assert ev('5x − 2m',x=F(-4),m=x)==ev('3(x − 2)',x=F(-4))==ev(q['v'])
        if q['s'] and k in 'ew': assert ev(q['s'][-1].split(' = ')[1])==x
for n,Q in ((2,Q2),(3,Q3)):
    assert len(Q)==20; check(Q); print(f'第 {n} 套 20 题逐行验算通过')
# ---------- OMML ----------
def rpr(sz,b=False,col=None):
    return f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:eastAsia="Microsoft YaHei" w:cs="Cambria Math"/>'+('<w:b/>' if b else '')+(f'<w:color w:val="{col}"/>' if col else '')+f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
def omml(s,sz,col=None):
    R=rpr(sz,col=col); ctl=f'<m:ctrlPr>{R}</m:ctrlPr>'
    def run(t): 
        plain='' if re.fullmatch(r'[a-z]',t) else '<m:rPr><m:sty m:val="p"/></m:rPr>'
        return f'<m:r>{plain}{R}<m:t xml:space="preserve">{escape(t)}</m:t></m:r>'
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
                pos+=1; p=s[pos]; pos+=1; b=out.pop()
                out.append(f'<m:sSup><m:sSupPr>{ctl}</m:sSupPr><m:e>{b}</m:e><m:sup>{run(p)}</m:sup></m:sSup>')
            else:
                m=re.match(r'(\d+[°′″])+|\d+(\.\d+)?|[a-z]|[^\d a-z{(\[|^/})\]]+| +',s[pos:]); 
                assert m,(s,pos); t=m[0]; pos+=len(t)
                if t.strip(): out.append(run(t))
        return ''.join(out)
    r=seq(''); assert pos==len(s),(s,pos)
    return f'<m:oMath>{r}</m:oMath>'
# ---------- WordprocessingML ----------
def T(t,sz=21,b=False,col=None):
    return '<w:r><w:rPr>'+('<w:b/>' if b else '')+(f'<w:color w:val="{col}"/>' if col else '')+f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr><w:t xml:space="preserve">{escape(t)}</w:t></w:r>'
def P(c,before=0,after=0,jc=None,ind=0,style=None,extra='',keep=False,line=None):
    return '<w:p><w:pPr>'+(f'<w:pStyle w:val="{style}"/>' if style else '')+('<w:keepNext/>' if keep else '')+extra+f'<w:spacing w:before="{before}" w:after="{after}"'+(f' w:line="{line}" w:lineRule="auto"' if line else '')+'/>'+(f'<w:ind w:left="{ind}"/>' if ind else '')+(f'<w:jc w:val="{jc}"/>' if jc else '')+f'</w:pPr>{c}</w:p>'
def mix(s,sz,msz):  # 中文文字 + 公式混排
    out=''
    for part in re.split(r'([\u4e00-\u9fff，。：；？“”、]+)',s):
        if not part.strip(): continue
        out+= T(part,sz) if re.match(r'[\u4e00-\u9fff，。：；？“”、]',part) else omml(part.strip(),msz)
    return out
def TC(c,w,borders='',shade=None,va='top',span=None):
    return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>'+(f'<w:gridSpan w:val="{span}"/>' if span else '')+(f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else '')+f'<w:vAlign w:val="{va}"/></w:tcPr>{c}</w:tc>'
def TR(cells,h=None,rule='atLeast',hdr=False):
    return '<w:tr><w:trPr><w:cantSplit/>'+(f'<w:trHeight w:val="{h}" w:hRule="{rule}"/>' if h else '')+('<w:tblHeader/>' if hdr else '')+'</w:trPr>'+''.join(cells)+'</w:tr>'
def TBL(rows,ws,grid=False):
    b=''.join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="AAAAAA"/>' for x in('top','left','bottom','right','insideH','insideV')) if grid else ''
    return f'<w:tbl><w:tblPr><w:tblW w:w="{sum(ws)}" w:type="dxa"/>'+(f'<w:tblBorders>{b}</w:tblBorders>' if grid else '')+'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'+''.join(f'<w:gridCol w:w="{w}"/>' for w in ws)+'</w:tblGrid>'+''.join(rows)+'</w:tbl>'
W=9978; HALF=W//2
def H(t,brk=False): return P(('<w:r><w:br w:type="page"/></w:r>' if False else '')+T(t,24,True),before=160,after=80,style='Heading1',extra='<w:pageBreakBefore/>' if brk else '',keep=True)
BOX='<w:pBdr><w:top w:val="single" w:sz="6" w:space="4" w:color="888888"/><w:bottom w:val="single" w:sz="6" w:space="4" w:color="888888"/></w:pBdr>'
def stmt(i,q,msz,sz=21):
    if 'pre' in q:
        if q['k']=='w': return P(T(f'({i}) ',sz,True)+T(q['pre']+' ',sz)+omml(q['q'],msz)+mix(q['post'],sz,msz),after=60)
        return P(T(f'({i}) ',sz,True)+T(q['pre'],sz),after=40)+P(omml(q['q'],msz),after=40,ind=360)+P(mix(q['post'],sz,msz),after=60,ind=360)
    return P(T(f'({i}) ',sz,True)+omml(q['q'],msz),after=60)
def hint(q):
    if 'ht' in q: return P(T(q['ht'],18,col='777777'),after=40)
    if 'h' in q: return P(T('先填：',18,col='777777')+''.join(omml(h,20,'555555')+T(' = ____　' if len(q['h'])>2 else ' = ______　',18,col='777777') for h in q['h']),after=40)
    return ''
SEC={1:'一、有理数混合运算（第 1–6 题）',7:'二、代数式化简（第 7–10 题）',11:'三、解方程（第 11–16 题）',17:'四、其它（第 17–20 题）'}
def qdoc(Q,no):
    b=P(T(f'计算综合训练（{no}）· 题目',36,True),jc='center',after=60,style='Title')
    b+=P(T({'二':'带提示：先填空，再计算','三':'不带提示：独立完成'}[no]+'　　共 20 题，每题 5 分',20,col='555555'),jc='center',after=120)
    b+=P(T('姓名：____________　　日期：____________　　用时：______ 分钟　　得分：______'),after=120)
    b+=P(T('三个习惯　',19,True)+T('① 第一行只做转换：写完回头数一遍，平方、绝对值、负号一个都不能少。② 最后一步先写“x = 右边 ÷ x 前面的数”，再约分。③ 方程代回去检验，其他题估一下大小。',19,col='333333'),extra=BOX,after=60,line=276)
    hs={1:3750,7:4080,13:4080,19:5200}; rows=[]
    def flush():
        nonlocal b,rows
        if rows: b+=TBL(rows,[HALF,HALF]); rows=[]
    for i in range(1,21,2):
        if i in SEC: flush(); b+=H(SEC[i],brk=i==7)
        elif i in(13,19): flush(); b+=P('',extra='<w:pageBreakBefore/>',line=20)
        h=hs[max(k for k in hs if k<=i)]
        eq=Q[i-1]['k']in'e'
        rows.append(TR([TC(stmt(j,Q[j-1],28,22)+hint(Q[j-1]),HALF) for j in(i,i+1)],h-((720 if no=='二' else 420) if eq else 0)))
        if eq: rows.append(TR([TC((P(T('移动了 ____ 项，变号 ____ 项　　x = ____ ÷ ____',18,col='777777'),after=60) if no=='二' else '')+P(T('检验：左边 = ________　右边 = ________',18,col='777777')),HALF) for _ in'12'],720 if no=='二' else 420))
    flush()
    ws=[1100,1500,2000,1500,1500,1300,1078]
    b+=H('错题自查（订正时填写，在对应的格子里打 √）')
    hd=['题号','错在第几行','漏符号/平方/绝对值','移项没变号','最后除反了','加减算错','其他']
    b+=TBL([TR([TC(P(T(h,18,True),jc='center'),w,shade='EEEEEE',va='center') for h,w in zip(hd,ws)],480,hdr=True)]+[TR([TC(P(''),w) for w in ws],480) for _ in range(6)],ws,True)
    return b+P('')
def adoc(Q,no):
    G='1F6B3A'
    b=P(T(f'计算综合训练（{no}）· 答案与解析',36,True),jc='center',after=60,style='Title')
    b+=P(T('先独立做完再对答案；每道题下面标了它对应的易错点',20,col='555555'),jc='center',after=120)
    b+=H('答案速查')
    w5=[W//5]*5
    def short(i,q): return P(T(f'{i}. ',20,True)+omml(((q.get('var','x')+' = ' if q['k']in'ew' else '')+q['a']),22))
    b+=TBL([TR([TC(short(j,Q[j-1]),w5[0],va='center') for j in range(r,r+5)],440) for r in(1,6,11,16)],w5,True)
    b+=H('错在哪一类？批改后数一数')
    ws=[2600,4978,2400]
    data=[(CAT[c],'、'.join(str(i) for i,q in enumerate(Q,1) if q['c']==c),'') for c in 'ABCDFE']
    b+=TBL([TR([TC(P(T(h,19,True)),w,shade='EEEEEE') for h,w in zip(['易错类型','对应题号','错了几题'],ws)],hdr=True)]+[TR([TC(P(T(c,19)),w) for c,w in zip(d,ws)],340) for d in data],ws,True)
    rows=[]
    def eqm(l,col): return '<w:r>'+rpr(23,col=col)+'<w:t xml:space="preserve">= </w:t></w:r>'+omml(l[2:],23,col)
    def cell(i):
        q=Q[i-1]; c=stmt(i,q,23,20)
        if q['k']=='e' or q['k']=='w':
            c+=''.join(P((T('解：',20) if n==0 else '')+omml(l,23),after=30,ind=360) for n,l in enumerate(q['s']))
            c+=P(omml(q.get('var','x')+' = '+q['a'],23,G),after=30,ind=360)
            c+=P(T('检验：'+('左边 = 右边 = ' if q['k']=='e' else '两边都等于 '),18,col='555555')+omml(q['v'],21),after=30,ind=360)
        else:
            L=list(q['s'])+q.get('s2',[])
            for n,l in enumerate(L):
                col=G if n==len(L)-1 else None
                if re.search(r'[\u4e00-\u9fff]',l): 
                    if l.startswith('原式'): x=T('原式 ',20)+eqm(l[3:],col)
                    else: x=mix(l,20,23)
                else: x=(T('解：原式 ',20) if n==0 and q['k'] not in 'nz' else '')+(eqm(l,col) if l[0]=='=' else omml(l,23,col))
                c+=P(x,after=30,ind=360)
        return c+P(T(f'〔{CAT[q["c"]]}〕',18,True,'8A4B00')+T(q['t'],18,col='444444'),before=30,after=160,ind=360)
    for i in range(1,21,2):
        if i in SEC:
            if rows: b+=TBL(rows,[HALF,HALF]); rows=[]
            b+=H(SEC[i],brk=False)
        rows.append(TR([TC(cell(i),HALF),TC(cell(i+1),HALF)]))
    return b+TBL(rows,[HALF,HALF])+P('')
NS='xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
X='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
FN='<w:rFonts w:ascii="Microsoft YaHei" w:hAnsi="Microsoft YaHei" w:eastAsia="Microsoft YaHei" w:cs="Microsoft YaHei"/>'
STY=f'''{X}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>{FN}<w:sz w:val="21"/><w:szCs w:val="21"/><w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style></w:styles>'''
def fld(n): return f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {n} </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
def save(name,body,title):
    doc=f'{X}<w:document {NS}><w:body>{body}<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="964" w:right="964" w:bottom="964" w:left="964" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>'
    P_='http://schemas.openxmlformats.org/'
    files={'[Content_Types].xml':f'{X}<Types xmlns="{P_}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
    '_rels/.rels':f'{X}<Relationships xmlns="{P_}package/2006/relationships"><Relationship Id="rId1" Type="{P_}officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="{P_}package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
    'word/_rels/document.xml.rels':f'{X}<Relationships xmlns="{P_}package/2006/relationships"><Relationship Id="rId1" Type="{P_}officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{P_}officeDocument/2006/relationships/footer" Target="footer1.xml"/></Relationships>',
    'docProps/core.xml':f'{X}<cp:coreProperties xmlns:cp="{P_}package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title></cp:coreProperties>',
    'word/document.xml':doc,'word/styles.xml':STY,
    'word/footer1.xml':f'{X}<w:ftr {NS}>{P(T("第 ",18)+fld("PAGE")+T(" 页 / 共 ",18)+fld("NUMPAGES")+T(" 页",18),jc="center")}</w:ftr>'}
    with zipfile.ZipFile(OUT+name,'w',zipfile.ZIP_DEFLATED) as z:
        for k,v in files.items(): z.writestr(k,v)
for no,Q in (('二',Q2),('三',Q3)):
    save(f'计算综合训练{no}-题目.docx',qdoc(Q,no),f'计算综合训练（{no}）· 题目')
    save(f'计算综合训练{no}-答案.docx',adoc(Q,no),f'计算综合训练（{no}）· 答案与解析')
