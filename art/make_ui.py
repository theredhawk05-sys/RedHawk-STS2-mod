from PIL import Image
import numpy as np, sys
def cut(img, box):
    im = img.convert("RGBA").crop(box)
    a = np.array(im).astype(int)
    # white-ish background -> transparent (flood from edges keeps inner whites like the shirt)
    from scipy import ndimage
    mn=a[...,:3].min(2); mx=a[...,:3].max(2); white=(mn>170)&((mx-mn)<22)
    lab, n = ndimage.label(white)
    edge = set(lab[0,:])|set(lab[-1,:])|set(lab[:,0])|set(lab[:,-1]); edge.discard(0)
    bg = np.isin(lab, list(edge))
    a[...,3] = np.where(bg, 0, 255)
    return Image.fromarray(a.astype('uint8'))
def fit(im, size, pad=4):
    bb = im.getbbox(); im = im.crop(bb)
    w,h = size; s = min((w-2*pad)/im.width,(h-2*pad)/im.height)
    im = im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))), Image.LANCZOS)
    out = Image.new("RGBA", size, (0,0,0,0)); out.paste(im, ((w-im.width)//2,(h-im.height)//2), im); return out
T = Image.open("art/turnaround.webp"); O = Image.open("art/outfit.jpg")
print(T.size, O.size)
face = cut(O, (10,10,200,260)); front = cut(T, (0,60,548,940))
face.save("art/_face.png"); front.save("art/_front.png")
# Character UI art (images/charui) is built by tools/make_charui.py.
bg = Image.new("RGBA",(420,420),(30,12,10,255)); f=fit(front,(420,420),10); bg.alpha_composite(f); bg.save("RedHawkMod/RedHawkMod/mod_image.png")
