"""Render a non-exporting three-angle preview from photos on a PES base head."""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.photo2face import load_photo, find_base, auto_base, GAME_FACES
from faceforge import photo_points
from faceforge.head import Head
from faceforge.reshape import reshape_to_photo, _yaw
from faceforge.phototex import photo_texture, SKIN_TEXTURE
from faceforge.sidephoto import check
from faceforge.multi_photo import is_front

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--photo', required=True); ap.add_argument('--base', required=True)
    ap.add_argument('--side', action='append', default=[]); ap.add_argument('--out', required=True)
    ap.add_argument('--no-hair', action='store_true', help='hide hair cards for a bald shape preview')
    ap.add_argument('--flame', action='store_true', help='use FLAME 2023 Open for the shape fit')
    ap.add_argument('--geometry-light', action='store_true', help='estimate lighting from the fitted head')
    a=ap.parse_args()
    photo_points.use(a.photo)                      # eyes and mouth corrected by hand
    photo=np.asarray(load_photo(a.photo)); base=auto_base(a.photo,'preview',quiet=True) if a.base=='auto' else find_base(a.base)
    sides=[]; fronts=[]
    for p in a.side:
        im=np.asarray(load_photo(p))
        try:
            if is_front(im): fronts.append(im); continue
            check(im); sides.append(im)
        except Exception as e: print(f'Skipped {p}: {e}')
    head=Head(base)
    reshape_to_photo(head,photo,side_photos=sides,use_flame=a.flame,front_photos=fronts)
    if a.no_hair:
        # Match the actual face-creation "bald" path: remove the hair meshes
        # and repaint the scalp with skin tone before rendering the preview.
        from faceforge.hair import make_bald
        make_bald(head)
    tex=photo_texture(head,photo,geometry_light=a.geometry_light)
    if a.no_hair:
        from faceforge.hairmatch import reference_uvs, texture_skin_colour
        from faceforge.scalp import paint_scalp
        ref_uv=reference_uvs(base)
        skin=texture_skin_colour(np.asarray(tex,np.float32),ref_uv)
        if skin is not None:
            tex,_=paint_scalp(tex,head.face.model('hair_high.fmdl'),ref_uv,0.0,skin,density=0.97,bald=True)
    tex=np.asarray(tex,np.float32)
    rendered=[]
    rotations=(0,30,65)
    names=('Front','Three-quarter','Profile')
    for angle,name in zip(rotations,names):
        r=head.render(512,rotation=_yaw(angle),textures={SKIN_TEXTURE:tex},hair_layers=8)
        rendered.append(Image.fromarray(r['image']))
    sheet=Image.new('RGB',(3*512,550),(25,35,52)); d=ImageDraw.Draw(sheet)
    for i,(im,name) in enumerate(zip(rendered,names)):
        sheet.paste(im,(i*512,0)); d.text((i*512+12,520),name+' — hidden areas use base head',fill='white')
    os.makedirs(os.path.dirname(a.out),exist_ok=True); sheet.save(a.out)
    print(a.out)
if __name__=='__main__': main()
