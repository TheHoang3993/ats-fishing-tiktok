import subprocess,sys
from PIL import Image,ImageDraw,ImageFont
clips=[('c1.mp4',1.4,7.7,'Leader Seaweir N5 fluorocarbon'),('c2.mp4',0.75,7.65,'Nước ngọt, nước biển đều dùng được')]
W,H=1080,1920
def cap(t,i):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);sz=64
    while True:
        f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',sz)
        w=d.textlength(t,font=f)
        if w<=880:break
        sz-=2
    x=(W-w)/2;y=1500
    d.rounded_rectangle((x-30,y-18,x+w+30,y+sz+30),20,fill=(0,0,0,150))
    d.text((x,y),t,font=f,fill=(255,255,255,255));im.alpha_composite(Image.open('../assets/logo_plate.png').convert('RGBA').resize((130,130)),(835,1675));im.save(f'cap{i}.png')
ins=[];fc=[]
for i,(f,s,e,t) in enumerate(clips):
    cap(t,i);ins+=['-ss',str(s),'-t',str(e-s),'-i',f]
for i in range(len(clips)):
    pass
for i in range(len(clips)):ins+=['-i',f'cap{i}.png']
n=len(clips)
for i in range(n):
    fc.append(f'[{i}:v]scale={W}:{H}:flags=lanczos,delogo=x=835:y=1675:w=130:h=130,eq=contrast=1.06:saturation=1.12,setsar=1[v{i}];[v{i}][{n+i}:v]overlay=0:0:format=auto[o{i}]')
    fc.append(f'[{i}:a]afade=t=in:d=0.05,afade=t=out:st={clips[i][2]-clips[i][1]-0.15}:d=0.15[a{i}]')
fc.append(''.join(f'[o{i}][a{i}]' for i in range(n))+f'concat=n={n}:v=1:a=1[v][a]')
fc.append('[v]setpts=PTS/1.12[vo];[a]atempo=1.12[ao]')
cmd=['ffmpeg','-y','-v','error']+ins+['-filter_complex',';'.join(fc),'-map','[vo]','-map','[ao]','-c:v','libx264','-preset','medium','-crf','18','-maxrate','5000k','-bufsize','10000k','-c:a','aac','-b:a','128k','speech.mp4']
subprocess.run(cmd,check=True)
