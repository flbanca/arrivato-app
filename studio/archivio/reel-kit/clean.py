# Toglie fasce di righe (avvisi GTT del giorno) e sfuma il fondo prima della tab bar.
from PIL import Image, ImageFilter
def cut(src,dst,cuts,bar=2340):
  im=Image.open(src).convert('RGB'); W,H=im.size
  keep=[];y=0
  for a,b in cuts: keep.append((y,a)); y=b
  keep.append((y,H)); out=Image.new('RGB',(W,H)); oy=0
  for a,b in keep: seg=im.crop((0,a,W,b)); out.paste(seg,(0,oy)); oy+=seg.height
  bg=im.resize((W//8,H//8)).filter(ImageFilter.GaussianBlur(14)).resize((W,H))
  end=bar-sum(b-a for a,b in cuts); out.paste(bg.crop((0,end,W,H)),(0,end))
  f=80; out.paste(Image.composite(bg.crop((0,end-f,W,end)),out.crop((0,end-f,W,end)),Image.linear_gradient('L').resize((W,f))),(0,end-f))
  out.save(dst)
