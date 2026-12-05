import os,json,http.client
from urllib.parse import urlsplit
U=urlsplit(os.environ['MAKEFUN_ENV_URL']);C=http.client.HTTPConnection(U.hostname,U.port)
def post(p,d):
 C.request('POST',p,json.dumps(d),{'Content-Type':'application/json'});return json.loads(C.getresponse().read())
S=[];J=[];P=[];K=[]
for i in range(32):
 r=i//4;f=i%4*2+r%2;ss=[];jj=[]
 for dr,df in ((1,-1),(1,1),(-1,-1),(-1,1)):
  a=r+dr;b=f+df;c=r+2*dr;d=f+2*df
  ss.append(a*4+b//2 if 0<=a<8 and 0<=b<8 else -1)
  jj.append(c*4+d//2 if 0<=c<8 and 0<=d<8 else -1)
 S.append(ss);J.append(jj)
 P.append((0,0,2,4,7,11,16,0)[r]+(3 if 2<=r<=5 and 2<=f<=5 else 0)-(f in (0,7))+(8 if r==0 and f in (2,6) else 4 if r==0 and f==4 else 0))
 K.append(3*(min(f,7-f)+min(r,7-r))-6)
def bits(x):
 while x:
  b=x&-x;yield b.bit_length()-1;x-=b
def moves(a,b,k,side):
 out=[]
 def jump(s,t,opp,cap,path):
  found=0
  for d in range(4):
   if not (k>>s&1) and (d//2!=side):continue
   m=S[t][d];n=J[t][d]
   if m<0 or n<0 or not (opp>>m&1) or ((a&~(1<<s)|b)&~cap)>>n&1:continue
   found=1;cc=cap|1<<m;pp=path+(n,)
   if not (k>>s&1) and n//4==(7 if side==0 else 0):out.append((s,n,cc,pp))
   else:jump(s,n,opp&~(1<<m),cc,pp)
  if not found and cap:out.append((s,t,cap,path))
 for s in bits(a):jump(s,s,b,0,(s,))
 if out:return out
 for s in bits(a):
  for d in range(4):
   if not (k>>s&1) and d//2!=side:continue
   n=S[s][d]
   if n>=0 and not ((a|b)>>n&1):out.append((s,n,0,(s,n)))
 return out
def apply(a,b,k,side,m):
 s,t,c,_=m;v=1<<s;z=1<<t;king=k&v
 a=a^v|z;b &=~c;k &=~(v|c)
 if king or t//4==(7 if side==0 else 0):k|=z
 return b,a,k
def evaluate(a,b,k,side):
 mat=100*(a.bit_count()-b.bit_count())+200*((a&k).bit_count()-(b&k).bit_count())
 v=mat+mat*(24-(a|b).bit_count())//96
 for i in bits(a):v+=K[i] if k>>i&1 else P[i if side==0 else 31-i]
 for i in bits(b):v-=K[i] if k>>i&1 else P[31-i if side==0 else i]
 return v
class Stop(Exception):pass
def choose(a,b,k,side,q,p,limit):
 tt={};kill={};nodes=0
 def search(a,b,k,side,q,p,depth,alpha,beta,ply):
  nonlocal nodes
  nodes+=1
  if nodes>limit:raise Stop
  if q>=40 or p>=400:return 0
  ms=moves(a,b,k,side)
  if not ms:return -30000+ply
  cap=ms[0][2]
  if depth<=0:
   v=evaluate(a,b,k,side)
   if v>=beta:return v
   alpha=max(alpha,v)
   if not cap:return v
  key=(a,b,k,side,q,p);old=tt.get(key)
  ms.sort(key=lambda m:(m==old, (m[2]&k).bit_count(),m[2].bit_count(),not(k>>m[0]&1) and m[1]//4==(7 if side==0 else 0),m==kill.get(ply)),reverse=True)
  best=-32000;bm=ms[0]
  for m in ms:
   x,y,z=apply(a,b,k,side,m);nq=0 if m[2] else q+1
   if best==-32000:v=-search(x,y,z,1-side,nq,p+1,depth-1,-beta,-alpha,ply+1)
   else:
    v=-search(x,y,z,1-side,nq,p+1,depth-1,-alpha-1,-alpha,ply+1)
    if alpha<v<beta:v=-search(x,y,z,1-side,nq,p+1,depth-1,-beta,-alpha,ply+1)
   if v>best:best=v;bm=m
   if v>alpha:alpha=v
   if alpha>=beta:
    if not m[2]:kill[ply]=m
    break
  tt[key]=bm
  return best
 ms=moves(a,b,k,side)
 if len(ms)==1:return ms[0]
 best=ms[0]
 for depth in range(1,100):
  try:
   search(a,b,k,side,q,p,depth,-32000,32000,0);best=tt.get((a,b,k,side,q,p),best)
  except Stop:break
 return best
def square(i):return chr(97+(i%4*2+i//4%2))+str(i//4+1)
count=0
while 1:
 g=post('/game',{})
 if g['status']=='done':break
 while g['status']=='your_move':
  legal=g['legal_moves'];move=legal[0]
  try:
   board,turn,q=g['position'].split();side=turn=='w';a=b=k=0
   for i,c in enumerate(board):
    if c.lower()==turn:a|=1<<i
    elif c!='.':b|=1<<i
    if c in 'BW':k|=1<<i
   p=g['plies'];limit=4096 if p<12 or count>=1300 else 8192 if count>=1000 else 16384
   m=choose(a,b,k,side,int(q),p,limit);candidate=''.join(map(square,m[3]))
   if candidate in legal:move=candidate
  except Exception:pass
  count+=1;g=post('/move',{'game':g['game'],'move':move})
