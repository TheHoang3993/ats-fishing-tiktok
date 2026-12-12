import json,subprocess,sys,os
from PIL import Image,ImageDraw,ImageFont
cfg=json.load(open('clips.json'))
W,H=720,1280
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def cap(text,out):
    im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im)
    s=46
    while s>20:
        f=ImageFont.truetype(font_path,s)
        if d.textlength(text,font=f)<=600:break
        s-=2
    w=d.textlength(text,font=f);x=(W-w)/2;y=1010
    d.rounded_rectangle((x-18,y-12,x+w+18,y+s+14),14,fill=(0,0,0,150))
    d.text((x,y),text,font=f,fill=(255,255,255,255));im.save(out)
parts=[]
for i,c in enumerate(cfg['clips']):
    png=f'cap{i}.png';cap(c['cap'],png)
    out=f'seg{i}.mp4'
    dur=c['end']-c['start']
    vf=f"[0:v]trim=start={c['start']}:end={c['end']},setpts=PTS-STARTPTS,scale=-2:{H},crop={W}:{H},eq=contrast=1.06:saturation=1.12[v0];[v0][1:v]overlay=0:0[v]"
    af=f"[0:a]atrim=start={c['start']}:end={c['end']},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={dur-0.08}:d=0.08[a]"
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',c['file'],'-loop','1','-t',str(dur),'-i',png,'-filter_complex',vf+';'+af,'-map','[v]','-map','[a]','-r','30','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-ar','44100','-ac','2','-shortest',out],check=True)
    parts.append(out)
open('list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i','list.txt','-c','copy','cat.mp4'],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','cat.mp4','-filter_complex','[0:v]setpts=PTS/1.12[v];[0:a]atempo=1.12,loudnorm=I=-16:TP=-1.5:LRA=11[a]','-map','[v]','-map','[a]','-c:v','libx264','-crf','20','-maxrate','3000k','-bufsize','6000k','-preset','medium','-c:a','aac','-b:a','128k','-movflags','+faststart','final.mp4'],check=True)
print(os.path.getsize('final.mp4')/1e6,'MB')
