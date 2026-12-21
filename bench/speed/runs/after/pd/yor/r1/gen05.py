import random, json, sys
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
def ref(st):
    n=len(st); i=0; pk=[]
    while i<n:
        if i+3>n: return [-1,len(pk)]
        ty,sq,nn=st[i],st[i+1],st[i+2]
        if ty not in (1,2,3) or not 0<=sq<=255 or not 0<=nn<=8 or (ty!=1 and nn!=0): return [-1,len(pk)]
        if i+4+nn>n: return [-1,len(pk)]
        ds=st[i+3:i+3+nn]
        if any(not 0<=d<=255 for d in ds): return [-1,len(pk)]
        s=ty+2*sq+3*nn+sum((j+4)*d for j,d in enumerate(ds))
        pk.append((ty,sq,ds,st[i+3+nn]==s%251)); i+=4+nn
    nxt=0; buf={}; closed=False; c=dict(bad=0,dup=0,oow=0,full=0,late=0,resets=0); out=[]; acks=[]
    for ty,sq,ds,ok in pk:
        if closed: c['late']+=1; continue
        if not ok: c['bad']+=1; continue
        if ty==3: buf={}; nxt=sq; c['resets']+=1
        else:
            off=(sq-nxt)%256
            if off<8:
                if sq in buf: c['dup']+=1
                elif off>0 and len(buf)>=4: c['full']+=1
                else:
                    buf[sq]=(ty,ds)
                    while nxt in buf and not closed:
                        t2,d2=buf.pop(nxt)
                        if t2==1: out+=d2
                        nxt=(nxt+1)%256
                        if t2==2: closed=True; buf={}
            elif off>=248: c['dup']+=1
            else: c['oow']+=1
        acks.append(nxt)
    return [int(closed),c['bad'],c['dup'],c['oow'],c['full'],c['late'],c['resets'],len(buf),len(out)]+out+[len(acks)]+acks
def pkt(ty,sq,ds,good=True):
    s=ty+2*sq+3*len(ds)+sum((j+4)*d for j,d in enumerate(ds))
    chk=s%251 if good else random.choice([(s%251+1)%251,random.randint(-1,300),-1,251+s%251 if s%251<50 else 0])
    return [ty,sq,len(ds)]+ds+[chk]
def gen():
    r=random.random()
    if r<0.08: return [random.randint(-1,300) for _ in range(random.randint(0,30))]
    st=[]; cnt=random.choice([0,0,0,250,random.randint(0,255)])
    lead=[]
    if cnt!=0 and random.random()<0.7: lead=pkt(3,cnt,[])
    st+=lead
    for _ in range(random.randint(0,40)):
        ty=random.choices([1,2,3],[12,1,1])[0]
        if ty==3:
            sq=random.choice([random.randint(0,255),random.randint(250,255),cnt%256])
            cnt=sq
        else:
            d=random.choice([0,0,0,1,1,2,3,4,5,6,7,8,9,-1,-2,-8,-9,-3,20,200])
            sq=(cnt+d)%256
            if d==0 and random.random()<0.8: cnt+=1
            if random.random()<0.15: cnt+=random.randint(1,3)
        ds=[] if ty!=1 else [random.choice([0,255,random.randint(0,255)]) for _ in range(random.choice([0,1,2,3,8,random.randint(0,8)]))]
        st+=pkt(ty,sq%256,ds,random.random()<0.88)
    if random.random()<0.1 and st:
        st[random.randrange(len(st))]=random.choice([-1,256,300,9,4,0])
    if random.random()<0.07 and st: st=st[:random.randrange(len(st))]
    return st[:300]
cases=[[],[1,0,0,1],[2,0,0,2],[3,5,0,13],[1],[1,0],[1,0,0],[1,0,9,0],[2,0,1,5,0],[4,0,0,4],[1,256,0,0]]
for _ in range(int(sys.argv[2]) if len(sys.argv)>2 else 600): cases.append(gen())
for c in cases: print(json.dumps({"args":[c],"expect":ref(c)}))
