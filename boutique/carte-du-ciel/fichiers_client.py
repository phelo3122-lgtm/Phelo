"""Les trois fichiers d'un client qui a choisi « Fichier à imprimer » : PDF A4, PDF A3 et image JPG.

Utilisé par commande.py et portrait/commande_portrait.py. Les trois montrent la même image, à 300 points par pouce.
Ils partent par e-mail : leur poids total reste sous 17 Mo, la limite sûre pour un message Gmail (25 Mo une fois codé).
Le JPG est au format A3 : c'est lui que demandent les sites et les bornes de tirage photo.
"""
from pathlib import Path

from PIL import Image, ImageCms

A3, A4 = (3508, 4961), (2480, 3508)                         # points exacts à 300 par pouce
LIMITE = 17e6                                              # octets, les trois fichiers ensemble
SRVB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def enregistrer(im, base, titre):
    """`im` : l'affiche au format A3. `base` : DOSSIER/1001-carte-du-ciel. Renvoie les trois chemins."""
    if im.size != A3:
        raise ValueError(f"image A3 attendue ({A3[0]} × {A3[1]} points), reçue : {im.size}")
    im, petite, base = im.convert("RGB"), im.convert("RGB").resize(A4, Image.LANCZOS), Path(base)
    sorties = [base.with_name(base.name + f) for f in ("-A4.pdf", "-A3.pdf", ".jpg")]
    for q in (95, 92, 90, 87, 84, 80):
        for page, f in zip((petite, im), sorties):
            page.save(f, "PDF", resolution=300, quality=q, subsampling=0, title=titre, author="Trouvaille", creator="Trouvaille", producer="Trouvaille")
        im.save(sorties[2], quality=q, subsampling=0, dpi=(300, 300), icc_profile=SRVB)
        poids = sum(f.stat().st_size for f in sorties)
        if poids <= LIMITE:
            break
    else:
        raise SystemExit(f"Fichiers trop lourds pour un e-mail ({poids / 1e6:.0f} Mo) : à envoyer par un lien.")
    print("✅ Les 3 fichiers à envoyer au client, " + f"{poids / 1e6:.1f} Mo en tout (qualité {q}) :")
    for f in sorties:
        print(f"   {f}")
    return sorties
