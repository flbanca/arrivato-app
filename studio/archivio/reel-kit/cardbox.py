# Trova i bordi della scheda che contiene il punto (x,y): scansiona dal punto verso l'esterno
# finché la luminosità cambia di colpo (bordo della scheda), poi rientra di INSET px.
import sys
from PIL import Image, ImageFilter
INSET=10
def box(path,x,y,th=5):
    im=Image.open(path).convert('L').filter(ImageFilter.GaussianBlur(1)); px=im.load(); W,H=im.size
    def walk(dx,dy,cx,cy):
        prev=px[cx,cy]; run=0
        while 2<cx<W-3 and 2<cy<H-3:
            cx+=dx; cy+=dy; v=px[cx,cy]
            if abs(v-prev)>th: return cx,cy
            prev=v
        return cx,cy
    # per i bordi verticali scansiona una riga vicino al punto, per quelli orizzontali una colonna a sinistra (lontano dal testo)
    l=walk(-1,0,x,y)[0]; r=walk(1,0,x,y)[0]
    cx=l+24
    t=walk(0,-1,cx,y)[1]; b=walk(0,1,cx,y)[1]
    return l+INSET,t+INSET,r-INSET,b-INSET
if __name__=='__main__':
    print(box(sys.argv[1],int(sys.argv[2]),int(sys.argv[3])))
