# -*- coding: utf-8 -*-
# © 2026 El Motorcito — Yoel Almirón. Todos los derechos reservados. Ver LICENSE.
"""Archivos de prueba del Taller 3D, armados en el momento (datos inventados: un "zorro" de cajas)."""
import struct, io, zipfile
def caja(x0,y0,z0,x1,y1,z1):
    v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return [(v[a],v[b],v[c]) for a,b,c in f]
def zorro_tris():
    # cuerpo + cabeza + cola que sobresale: caja total 40 x 32 x 52 mm
    return caja(0,0,0,28,32,40) + caja(4,6,40,24,26,52) + caja(28,10,2,40,22,14)
def stl_bin(tris, escala=1.0):
    b=io.BytesIO(); b.write(b"zorro de prueba".ljust(80,b" ")); b.write(struct.pack("<I",len(tris)))
    for t in tris:
        b.write(struct.pack("<3f",0,0,0))
        for p in t: b.write(struct.pack("<3f",*[c*escala for c in p]))
        b.write(b"\0\0")
    return b.getvalue()
def stl_ascii(tris):
    s=["solid zorro"]
    for t in tris:
        s.append(" facet normal 0 0 0\n  outer loop")
        for p in t: s.append("   vertex %g %g %g"%p)
        s.append("  endloop\n endfacet")
    s.append("endsolid zorro"); return "\n".join(s).encode()
def tmf(objetos):
    """objetos: [(nombre, tris, color_hex, (dx,dy,dz))] → 3MF con colores de Bambu."""
    res=[];items=[]
    for i,(n,tris,c,d) in enumerate(objetos):
        vs=[];ix={};ts=[]
        for t in tris:
            ids=[]
            for p in t:
                if p not in ix: ix[p]=len(vs); vs.append(p)
                ids.append(ix[p])
            ts.append(ids)
        res.append('<object id="%d" name="%s" type="model"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>'%(i+1,n,"".join('<vertex x="%g" y="%g" z="%g"/>'%p for p in vs),"".join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(t) for t in ts)))
        items.append('<item objectid="%d" transform="1 0 0 0 1 0 0 0 1 %g %g %g"/>'%(i+1,*d))
    model='<?xml version="1.0"?><model unit="millimeter" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>%s</resources><build>%s</build></model>'%("".join(res),"".join(items))
    cfg='<?xml version="1.0"?><config>'+"".join('<object id="%d"><metadata key="extruder" value="%d"/></object>'%(i+1,i+1) for i in range(len(objetos)))+'</config>'
    import json
    ps=json.dumps({"filament_colour":[o[2] for o in objetos]})
    b=io.BytesIO(); z=zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED)
    z.writestr("[Content_Types].xml",'<?xml version="1.0"?><Types/>'); z.writestr("3D/3dmodel.model",model)
    z.writestr("Metadata/model_settings.config",cfg); z.writestr("Metadata/project_settings.config",ps); z.close()
    return b.getvalue()
