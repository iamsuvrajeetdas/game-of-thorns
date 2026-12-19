from pathlib import Path
from PIL import Image, ImageOps
import argparse,json
p=argparse.ArgumentParser();p.add_argument('run');a=p.parse_args();r=Path(a.run)
source=r/'qa/frames-original'; dest=r/'qa/frames'; dest.mkdir(parents=True,exist_ok=True)
manifest=json.loads((source/'frames-manifest.json').read_text()); report=[]
for row in manifest['rows']:
 state=row['state']; files=sorted((source/state).glob('*.png')); frames=[Image.open(f).convert('RGBA') for f in files]
 bounds=[im.getchannel('A').point(lambda v:255 if v>16 else 0).getbbox() for im in frames]
 ground=max(b[3] for b in bounds); top=min(b[1] for b in bounds); maxwidth=max(b[2]-b[0] for b in bounds)
 firstheight=bounds[0][3]-bounds[0][1]
 scale=1.0 if state=='jumping' else min(157/firstheight,180/maxwidth,198/(ground-top))
 target=dest/state;target.mkdir(parents=True,exist_ok=True)
 def foot_center(im):
  alpha=im.getchannel('A'); box=alpha.point(lambda v:255 if v>16 else 0).getbbox(); coords=[x for y in range(box[3]-25,box[3]) for x in range(192) if alpha.getpixel((x,y))>32]; return sum(coords)/len(coords)
 foot_centers=[foot_center(im) for im in frames]
 for i,im in enumerate(frames):
  resized=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
  normalized=Image.new('RGBA',(192,208)); normalized.alpha_composite(resized,(round(96-96*scale + (foot_centers[0]-foot_centers[i])*scale) if state=='waving' else round(96-96*scale),round(203-ground*scale)))
  normalized.save(target/f'{i:02}.png')
 report.append({'state':state,'shared_row_scale':scale,'source_ground':ground,'target_ground':203,'first_height_before':firstheight,'first_height_target':round(firstheight*scale)})
# Derive left locomotion from the exact registered rightward frames, preserving order.
for f in sorted((dest/'running-right').glob('*.png')): ImageOps.mirror(Image.open(f)).save(dest/'running-left'/f.name)
(dest/'frames-manifest.json').write_text(json.dumps(manifest,indent=2))
(r/'qa/standard-registration.json').write_text(json.dumps({'method':'shared similarity transform per generated row, common 203px baseline, 157px resting-height target; jumping preserves airborne displacement; left gait mirrors final right frames','rows':report},indent=2))
print(json.dumps({'ok':True,'rows':report},indent=2))
