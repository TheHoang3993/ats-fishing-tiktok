import subprocess,sys,numpy as np
def seg(f):
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-af','highpass=f=250,lowpass=f=3800','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
    a=np.frombuffer(raw,dtype=np.float32); n=1600
    r=[20*np.log10(np.sqrt(np.mean(a[i:i+n]**2))+1e-9) for i in range(0,len(a)-n,n)]
    r=np.array(r); floor=np.percentile(r,10); th=floor+7
    on=r>th; out=[];s=None
    for i,v in enumerate(on):
        if v and s is None:s=i
        if not v and s is not None:out.append([s/10,i/10]);s=None
    if s is not None:out.append([s/10,len(on)/10])
    m=[]
    for x in out:
        if m and x[0]-m[-1][1]<1.0:m[-1][1]=x[1]
        else:m.append(x)
    return round(floor,1),m
for f in sys.argv[1:]:print(f,seg(f))
