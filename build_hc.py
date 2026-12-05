import subprocess,sys
from PIL import Image,ImageDraw,ImageFont
S='/tmp/claude-0/-home-claude-ats-fishing-tiktok/9ec436c0-995e-5786-a9a0-db048a064968/scratchpad/hc'
clips=[(1,0.6,7.75,"Hộp chì in vạch tiện lợi"),(2,0.25,5.86,"Hộp nhựa trong nhiều ngăn"),(3,0.6,3.0,"Chì đen, đầu xanh dễ phân biệt"),
(4,0.8,5.27,"In vạch rõ ràng, dễ nhận cỡ"),(5,0.3,8.28,"Hộp 50 viên: cỡ 1,5g đến 3,5g"),(6,0.1,7.9,"Hộp 100 viên: cỡ 2g đến 4g"),
(7,0.1,4.83,"Thay chì theo điểm câu rất tiện"),(8,0.1,5.89,"Nhấp giỏ hàng để mua nhé")]
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',40)
for n,a,b,t in clips:
    im=Image.new('RGBA',(720,1280),(0,0,0,0));d=ImageDraw.Draw(im)
    w=d.textlength(t,font=f);x=(720-w)/2;y=1000
    d.rounded_rectangle((x-24,y-14,x+w+24,y+62),18,fill=(0,0,0,150))
    d.text((x,y),t,font=f,fill=(255,255,255,255),stroke_width=1,stroke_fill=(0,0,0,255))
    im.save(f'{S}/seg/cap{n}.png')
    cmd=['ffmpeg','-v','error','-y','-ss',str(a),'-to',str(b),'-i',f'{S}/raw/c0{n}.mp4','-i',f'{S}/seg/cap{n}.png','-filter_complex',
    '[0:v]scale=720:1280,eq=contrast=1.06:saturation=1.12[v];[v][1:v]overlay[o]','-map','[o]','-map','0:a','-af',f'afade=t=in:d=0.03,afade=t=out:st={b-a-0.1:.2f}:d=0.1',
    '-c:v','libx264','-crf','17','-preset','fast','-r','30','-pix_fmt','yuv420p','-c:a','aac','-ar','44100','-ac','2',f'{S}/seg/s{n}.mp4']
    subprocess.run(cmd,check=True)
open(f'{S}/seg/list.txt','w').write(''.join(f"file 's{n}.mp4'\n" for n,*_ in clips))
