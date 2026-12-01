import os,json,http.client
from urllib.parse import urlsplit

U=urlsplit(os.environ['MAKEFUN_ENV_URL'])
C=http.client.HTTPConnection(U.hostname,U.port or 80)
def post(p,x):
 C.request('POST',U.path.rstrip('/')+p,json.dumps(x),{'Content-Type':'application/json'})
 r=C.getresponse();return json.loads(r.read())

S=[]
for i in range(32):
 r=i//4;f=i%4*2+r%2;a=[]
 for dr,df in ((1,-1),(1,1),(-1,-1),(-1,1)):
  t=[]
  for n in (1,2):
   y=r+dr*n;x=f+df*n
   t.append(y*4+x//2 if 0<=y<8 and 0<=x<8 else -1)
  a.append(t)
 S.append(a)
P=[];K=[]
for i in range(32):
 r=i//4;f=i%4*2+r%2
 P.append((0,0,2,4,7,11,16,0)[r]+(3 if 2<=r<=5 and 2<=f<=5 else 0)-(f in (0,7))+(8 if r==0 and f in (2,6) else 4 if r==0 and f==4 else 0))
 K.append(3*(min(f,7-f)+min(r,7-r))-6)
def bits(x):
 while x:
  b=x&-x;yield b.bit_length()-1;x-=b
def moves(b,w,k,s):
 own=b if s==0 else w;opp=w if s==0 else b;out=[]
 def jump(i,o,e,c,path,king):
  found=0
  for d,(t,u) in enumerate(S[i]):
   if not king and (d<2)!=(s==0):continue
   if u>=0 and e>>t&1 and not (o|e)>>u&1:
    found=1;v=1<<u;z=1<<t
    if not king and (u//4==7 if s==0 else u//4==0):out.append((path+[u],c|z,1))
    else:jump(u,o^(1<<i)^v,e^z,c|z,path+[u],king)
  if not found and c:out.append((path,c,0))
 for i in bits(own):jump(i,own,opp,0,[i],bool(k>>i&1))
 if out:return out
 for i in bits(own):
  for d,(t,u) in enumerate(S[i]):
   if t>=0 and not (own|opp)>>t&1 and (k>>i&1 or (d<2)==(s==0)):
    out.append(([i,t],0,int(not(k>>i&1) and (t//4==7 if s==0 else t//4==0))))
 return out
def play(b,w,k,s,m):
 p,c,h=m;i=p[0];j=p[-1];a=(1<<i)^(1<<j)
 if s==0:b^=a;w&=~c
 else:w^=a;b&=~c
 king=k>>i&1;k&=~(c|1<<i|1<<j)
 if king or h:k|=1<<j
 return b,w,k
def evaluate(b,w,k,s):
 v=0
 for side,bb in enumerate((b,w)):
  t=0
  for i in bits(bb):
   j=i if side==0 else 31-i
   t+=300+K[j] if k>>i&1 else 100+P[j]
  v+=t if side==0 else -t
 mat=100*((b&~k).bit_count()-(w&~k).bit_count())+300*((b&k).bit_count()-(w&k).bit_count())
 v+=mat*(24-(b|w).bit_count())//96
 return v if s==0 else -v
def name(m):
 return ''.join(chr(97+(i%4*2+i//4%2))+str(i//4+1) for i in m[0])
count=0
def choose(g):
 global nodes,limit,tt,kill
 legal=g['legal_moves'];pos,turn,q=g['position'].split();s=int(turn=='w');b=w=k=0
 for i,c in enumerate(pos):
  if c.lower()=='b':b|=1<<i
  if c.lower()=='w':w|=1<<i
  if c.isupper():k|=1<<i
 ms=moves(b,w,k,s);valid=[m for m in ms if name(m) in legal]
 if not valid:return legal[0]
 if len(valid)==1:return name(valid[0])
 limit=(4096 if g['plies']<12 else 16384) if count<150 else 2048 if count<350 else 512;nodes=0;tt={};kill={};best=valid[0]
 def search(b,w,k,s,q,p,d,a,z,ply):
  global nodes
  nodes+=1
  if nodes>limit:raise StopIteration
  if q>=40 or p>=400:return 0
  mm=moves(b,w,k,s)
  if not mm:return -30000+ply
  capture=bool(mm[0][1])
  if d<=0:
   v=evaluate(b,w,k,s)
   if v>=z:return v
   a=max(a,v)
   if not capture:return v
  key=(b,w,k,s,q,p);hint=tt.get(key);killer=kill.get(ply)
  mm.sort(key=lambda m:(m==hint,(m[1]&k).bit_count(),m[1].bit_count(),m[2],m==killer),reverse=True)
  value=v if d<=0 else -32000;bm=mm[0]
  for n,m in enumerate(mm):
   x,y,t=play(b,w,k,s,m);nq=0 if m[1] else q+1
   if n and d>0:
    v=-search(x,y,t,1-s,nq,p+1,d-1,-a-1,-a,ply+1)
    if a<v<z:v=-search(x,y,t,1-s,nq,p+1,d-1,-z,-a,ply+1)
   else:v=-search(x,y,t,1-s,nq,p+1,d-1,-z,-a,ply+1)
   if v>value:value=v;bm=m
   if v>a:a=v
   if a>=z:
    if not m[1]:kill[ply]=m
    break
  tt[key]=bm
  return value
 for depth in range(1,100):
  try:
   a=-32000;pick=best
   valid.sort(key=lambda m:m!=best)
   for m in valid:
    x,y,t=play(b,w,k,s,m)
    v=-search(x,y,t,1-s,0 if m[1] else int(q)+1,g['plies']+1,depth-1,-32000,-a,1)
    if v>a:a=v;pick=m
   best=pick
   if abs(a)>29000:break
  except StopIteration:break
 return name(best)
while 1:
 g=post('/game',{})
 if g['status']=='done':break
 while g['status']=='your_move':
  count+=1
  try:m=choose(g)
  except Exception:m=g['legal_moves'][0]
  if m not in g['legal_moves']:m=g['legal_moves'][0]
  g=post('/move',{'game':g['game'],'move':m})
