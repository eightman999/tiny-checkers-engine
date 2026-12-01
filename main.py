# Tiny checkers engine for the make.fun competition.
# Plays games over HTTP against the env at MAKEFUN_ENV_URL.
# Search is alpha-beta with a transposition table and iterative
# deepening under a fixed node budget (never a clock), so replays
# are deterministic. Captures are forced and are searched past
# the depth limit. The whole engine is this one file.
# Budget: 7,500 nodes per move; king value 290 against a man at 100.
import json,os,urllib.request as U
E=os.environ["MAKEFUN_ENV_URL"]
def post(p,b):
 r=U.Request(E+p,data=json.dumps(b).encode(),headers={"content-type":"application/json"})
 return json.load(U.urlopen(r))
ST=[];JP=[];NM=[]
for s in range(32):
 r=s//4;f=(s%4)*2+r%2;NM.append("abcdefgh"[f]+str(r+1));a=[];c=[]
 for dr,df in((1,-1),(1,1),(-1,-1),(-1,1)):
  r1,f1,r2,f2=r+dr,f+df,r+2*dr,f+2*df
  a.append(r1*4+f1//2 if 0<=r1<8 and 0<=f1<8 else -1)
  c.append(r2*4+f2//2 if 0<=r2<8 and 0<=f2<8 else -1)
 ST.append(a);JP.append(c)
D={1:(0,1),-1:(2,3),2:(0,1,2,3),-2:(0,1,2,3)}
V={1:100,2:290,-1:-100,-2:-290}
AV=(0,4,9,15,23,34,48,0)
PM=[];PK=[]
for s in range(32):
 r=s//4;f=(s%4)*2+r%2
 PM.append(AV[r]+(3 if 2<=f<=5 else 0)+(5 if r==0 else 0))
 PK.append(int(10-abs(r-3.5)*2-abs(f-3.5)))
def ev(b):
 s=0
 for i,p in enumerate(b):
  if p==1:s+=100+PM[i]
  elif p==-1:s-=100+PM[31-i]
  elif p==2:s+=290+PK[i]
  elif p==-2:s-=290+PK[31-i]
 return s
def caps(b,sd):
 o=[]
 for s in range(32):
  p=b[s]
  if not p or p*sd<=0:continue
  def dfs(cs,cp,pa,cv):
   fd=False
   for d in D[cp]:
    m=ST[cs][d];l=JP[cs][d]
    if m<0 or l<0:continue
    q=b[m]
    if q*sd<0 and not b[l]:
     fd=True;b[cs]=0;b[m]=0;b[l]=cp
     if cp==1 and l>=28 or cp==-1 and l<4:
      b[l]=cp*2;o.append((pa+(l,),list(b),cv+abs(V[q])));b[l]=cp
     else:dfs(l,cp,pa+(l,),cv+abs(V[q]))
     b[cs]=cp;b[m]=q;b[l]=0
   if not fd and len(pa)>1:o.append((pa,list(b),cv))
  dfs(s,p,(s,),0)
 return o
# Generate legal moves (forced captures first, else quiet moves), sorted by capture/promotion value.
def gen(b,sd):
 c=caps(b,sd)
 if c:c.sort(key=lambda m:-m[2]);return c,True
 o=[]
 for s in range(32):
  p=b[s]
  if not p or p*sd<=0:continue
  for d in D[p]:
   t=ST[s][d]
   if t>=0 and not b[t]:
    n=list(b);n[s]=0;n[t]=2 if p==1 and t>=28 else -2 if p==-1 and t<4 else p
    o.append(((s,t),n,40 if n[t]!=p else 0))
 o.sort(key=lambda m:-m[2]);return o,False
ND=[0];BD=[9000];AB=[False];TT={}
# Alpha-beta search with transposition table, node-budget abort, and forced-capture extension past depth 0.
def sr(b,sd,dp,al,be,nc):
 ND[0]+=1
 if ND[0]>BD[0]:AB[0]=True;return 0
 mv,ic=gen(b,sd)
 if not mv:return -100000-dp
 if nc>=40:return 0
 if dp<=0 and not ic:return sd*ev(b)
 k=None
 if dp>0:
  k=(bytes(x+2 for x in b),sd);e=TT.get(k)
  if e and e[0]>=dp:
   if e[2]==0:return e[1]
   if e[2]==1:al=max(al,e[1])
   else:be=min(be,e[1])
   if al>=be:return e[1]
 a0=al;bs=-10**9;bm=None
 if dp>0:
  e=TT.get(k)
  if e and e[3]:mv.sort(key=lambda m:m[0]!=e[3])
 for pa,nb,cv in mv:
  v=-sr(nb,-sd,dp-1 if dp>0 else 0,-be,-al,0 if ic else nc+1)
  if AB[0]:return 0
  if v>bs:bs=v;bm=pa
  if v>al:al=v
  if al>=be:break
 if k and not AB[0]:
  TT[k]=(dp,bs,2 if bs<=a0 else 1 if bs>=be else 0,bm)
 return bs
# Choose the best move via iterative deepening under a fixed node budget and return it as a coordinate string.
def choose(b,sd,nc):
 mv,ic=gen(b,sd)
 if len(mv)==1:return "".join(NM[s] for s in mv[0][0])
 TT.clear();bp=mv[0][0];dp=1
 BD[0]=7500
 while dp<=24:
  ND[0]=0;AB[0]=False;al=-10**9;bs=-10**9;bm=None
  for pa,nb,cv in mv:
   v=-sr(nb,-sd,dp-1,-10**9,-al if bs>-10**9 else 10**9,0 if ic else nc+1)
   if AB[0]:break
   if v>bs:bs=v;bm=pa
   if v>al:al=v
  if AB[0] or bm is None:break
  bp=bm;dp+=1
 return "".join(NM[s] for s in bp)
MP={".":0,"b":1,"B":2,"w":-1,"W":-2}
while True:
 g=post("/game",{})
 if g["status"]=="done":break
 while g["status"]=="your_move":
  f=g["position"].split();b=[MP[c] for c in f[0]];sd=1 if f[1]=="b" else -1
  mv=choose(b,sd,int(f[2]))
  if mv not in g["legal_moves"]:mv=g["legal_moves"][0]
  g=post("/move",{"game":g["game"],"move":mv})
