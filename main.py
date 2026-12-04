import os,json,http.client
from urllib.parse import urlsplit

S=[];J=[];C=[]
for i in range(32):
 r=i//4;f=i%4*2+r%2
 C.append(chr(97+f)+str(r+1));a=[];b=[]
 for dr,df in ((1,-1),(1,1),(-1,-1),(-1,1)):
  def sq(y,x):return y*4+x//2 if 0<=y<8 and 0<=x<8 else -1
  a.append(sq(r+dr,f+df));b.append(sq(r+2*dr,f+2*df))
 S.append(a);J.append(b)

def moves(x,y,k,s):
 out=[];occ=x|y
 def jump(p,q,enemy,caps,path,king):
  found=0
  for d in range(4):
   if not king and (d//2)!=s:continue
   a=S[q][d];b=J[q][d]
   if a>=0 and b>=0 and enemy>>a&1 and not ((occ^(1<<p)^caps)>>b&1):
    found=1;t=caps|1<<a;z=path+C[b]
    if not king and b//4==(7 if s==0 else 0):out.append((p,b,t,1,z))
    else:jump(p,b,enemy^(1<<a),t,z,king)
  if not found and caps:out.append((p,q,caps,0,path))
 v=x
 while v:
  bit=v&-v;p=bit.bit_length()-1;v-=bit
  jump(p,p,y,0,C[p],bool(k&bit))
 if out:return out
 v=x
 while v:
  bit=v&-v;p=bit.bit_length()-1;v-=bit
  for d in range(4):
   if not k&bit and d//2!=s:continue
   q=S[p][d]
   if q>=0 and not occ>>q&1:out.append((p,q,0,int(not k&bit and q//4==(7 if s==0 else 0)),C[p]+C[q]))
 return out

def play(x,y,k,m):
 p,q,c,z,_=m;a=1<<p;b=1<<q
 return y^c,(x^a)|b,(k&~(a|c))|(b if k&a or z else 0)

P=[];K=[]
for i in range(32):
 r=i//4;f=i%4*2+r%2
 P.append((0,0,2,4,7,11,16,0)[r]+(3 if 2<=r<=5 and 2<=f<=5 else 0)-(f in (0,7))+(8 if r==0 and f in (2,6) else 4 if r==0 and f==4 else 0))
 K.append(3*(min(f,7-f)+min(r,7-r))-6)
def ev(x,y,k,s):
 score=0;mat=0
 for bits,sign,side in ((x,1,s),(y,-1,1-s)):
  while bits:
   a=bits&-bits;i=a.bit_length()-1;bits-=a;j=i if side==0 else 31-i
   v=300 if k&a else 100;mat+=sign*v
   score+=sign*(v+(K[j] if k&a else P[j]))
 return score+mat*(24-(x|y).bit_count())//96

class Stop(Exception):pass
def choose(pos,legal,ply,total):
 global nodes,limit,tt,kill
 board,side,quiet=pos.split();s=int(side=='w');x=y=k=0
 for i,c in enumerate(board):
  if c!='.':
   if (c.lower()=='w')==bool(s):x|=1<<i
   else:y|=1<<i
   if c.isupper():k|=1<<i
 ms=moves(x,y,k,s);allowed={m[4]:m for m in ms};best=next((allowed[v] for v in legal if v in allowed),None)
 if len(legal)==1 or best is None:return legal[0]
 nodes=0;limit=4096 if ply<12 else 16384 if total<1200 else 8192 if total<1500 else 4096;tt={};kill={}
 def search(x,y,k,s,q,p,d,a,b,h):
  global nodes
  nodes+=1
  if nodes>limit:raise Stop
  if q>=40 or p>=400:return 0
  m=moves(x,y,k,s)
  if not m:return -10000+h
  if d<=0:
   v=ev(x,y,k,s)
   if not m[0][2]:return v
   if v>=b:return v
   a=max(a,v)
  key=(x,y,k,s,q,p);t=tt.get(key);killer=kill.get(h)
  m.sort(key=lambda z:(z==t, (z[2]&k).bit_count()*200+z[2].bit_count()*100, z[3],z==killer),reverse=True)
  bestmove=m[0];v=-20000
  for n,z in enumerate(m):
   X,Y,K=play(x,y,k,z)
   Q=0 if z[2] else q+1
   score=-search(X,Y,K,1-s,Q,p+1,d-1,-b if not n else -a-1,-a,h+1)
   if n and a<score<b:score=-search(X,Y,K,1-s,Q,p+1,d-1,-b,-a,h+1)
   if score>v:v=score;bestmove=z
   if score>a:a=score
   if a>=b:
    if not z[2]:kill[h]=z
    break
  tt[key]=bestmove
  return v
 for depth in range(1,99):
  try:
   ordered=sorted(ms,key=lambda z:z==best,reverse=True);a=-20000;candidate=best
   for z in ordered:
    X,Y,K=play(x,y,k,z)
    v=-search(X,Y,K,1-s,0 if z[2] else int(quiet)+1,ply+1,depth-1,-20000,-a,1)
    if v>a:a=v;candidate=z
   best=candidate
   if abs(a)>9900:break
  except Stop:break
 return best[4] if best[4] in legal else legal[0]

u=urlsplit(os.environ['MAKEFUN_ENV_URL']);conn=http.client.HTTPConnection(u.hostname,u.port)
def post(path,data):
 conn.request('POST',path,json.dumps(data),{'Content-Type':'application/json'});return json.loads(conn.getresponse().read())
total=0
while 1:
 g=post('/game',{})
 if g['status']=='done':break
 while g['status']=='your_move':
  legal=g['legal_moves']
  try:m=choose(g['position'],legal,g['plies'],total)
  except Exception:m=legal[0]
  total+=1;g=post('/move',{'game':g['game'],'move':m})
