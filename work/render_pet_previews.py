from pathlib import Path
import argparse, importlib.util, json, subprocess
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

parser=argparse.ArgumentParser()
parser.add_argument('atlas'); parser.add_argument('--out',required=True)
args=parser.parse_args()
a=Image.open(args.atlas).convert('RGBA'); assert a.size==(1536,2288)
out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
script=Path('/Users/suvrajeet/.codex/plugins/cache/openai-curated-remote/work-pets/0.1.6/skills/create-pet/scripts/render_animation_previews.py')
spec=importlib.util.spec_from_file_location('pet_renderer',script); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
frames_root=out/'frames'
rows=list(mod.ROW_DURATIONS)
state_frames={}
for row,state in enumerate(rows):
    state_frames[state]=[]
    target=frames_root/state; target.mkdir(parents=True,exist_ok=True)
    for col in range(len(mod.ROW_DURATIONS[state])):
        cell=a.crop((192*col,208*row,192*(col+1),208*(row+1)))
        cell.save(target/f'{col:02}.png'); state_frames[state].append(cell)
        
subprocess.run([__import__('sys').executable,str(script),'--frames-root',str(frames_root),'--output-dir',str(out/'states')],check=True)
try: font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16)
except OSError: font=ImageFont.load_default()

def panel(cell,label):
    p=Image.new('RGB',(232,256),(233,229,222)); p.paste(cell,(20,16),cell)
    d=ImageDraw.Draw(p); d.text((116,238),label,font=font,anchor='mm',fill=(35,32,29)); return p

def gif(frames,durations,path):
    frames[0].save(path,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2,optimize=False)

friendly={'idle':'Resting','running-right':'Walking right','running-left':'Walking left','waving':'Greeting','jumping':'Jumping','failed':'Disappointed','waiting':'Waiting for you','running':'Working','review':'Reviewing'}
allframes=[]; alldurations=[]
for state in rows:
    for cell,duration in zip(state_frames[state],mod.ROW_DURATIONS[state]):
        allframes.append(panel(cell,friendly[state])); alldurations.append(duration)
gif(allframes,alldurations,out/'onyx-all-states.gif')
seq=state_frames['idle']+state_frames['jumping']+state_frames['idle']
durations=mod.ROW_DURATIONS['idle']+mod.ROW_DURATIONS['jumping']+mod.ROW_DURATIONS['idle']
gif(seq,durations,out/'idle-jump-idle.gif')
labels=['000','022.5','045','067.5','090','112.5','135','157.5','180','202.5','225','247.5','270','292.5','315','337.5']
look=[a.crop((i%8*192,(9+i//8)*208,(i%8+1)*192,(10+i//8)*208)) for i in range(16)]
gif([panel(c,f'Look {l} degrees') for c,l in zip(look,labels)],[160]*16,out/'onyx-look-loop.gif')
selected=[('idle',0),('waving',2),('jumping',2),('review',3)]
stills=Image.new('RGB',(232*4,256),(233,229,222))
for n,(state,index) in enumerate(selected): stills.paste(panel(state_frames[state][index],f'{friendly[state]} - frame {index+1}'),(232*n,0))
stills.save(out/'onyx-motion-stills.png')
# Encode a copy of the exact preview frames as MP4, using 50 fps to retain 10ms timing units.
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
proc=subprocess.Popen([ffmpeg,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','232x256','-r','50','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'onyx-all-states.mp4')],stdin=subprocess.PIPE)
for frame,duration in zip(allframes,alldurations):
    for _ in range(max(1,round(duration/20))): proc.stdin.write(frame.tobytes())
proc.stdin.close(); assert proc.wait()==0
(out/'preview-manifest.json').write_text(json.dumps({'source_atlas':str(Path(args.atlas).resolve()),'states':rows,'all_state_frame_count':len(allframes),'look_frames':16,'files':[p.name for p in out.iterdir() if p.is_file()]},indent=2))
print(json.dumps({'ok':True,'out':str(out),'states':len(rows),'all_state_frames':len(allframes),'look_frames':len(look)}))
