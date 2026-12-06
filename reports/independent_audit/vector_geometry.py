"""Verify vector geometry, not just the plotting script's intention."""
from pathlib import Path
import xml.etree.ElementTree as ET
import re,json
import numpy as np
import pandas as pd
from matplotlib import colormaps,colors
OUT=Path(__file__).resolve().parent; SRC=OUT.parent/'thesis_evidence_verified'
ns={'s':'http://www.w3.org/2000/svg'}
tree=ET.parse(SRC/'05_phan_vi_hieu_chuan.svg')
groups={g.get('id'):g for g in tree.findall('.//s:g',ns)}
nums=lambda s:np.array([float(x) for x in re.findall(r'-?\d+(?:\.\d+)?(?:e[+-]?\d+)?',s)])
a=np.load(OUT/'independent_calib.npz'); p,y=a['p'],a['y']
hist=[]
for label,offset in [(0,3),(1,83)]:
    counts,edges=np.histogram(p[y==label],bins=np.linspace(0,1,81))
    coords=np.array([nums(groups[f'patch_{offset+i}'].find('s:path',ns).get('d')) for i in range(80)])
    # x boundaries must be equally spaced, and top pixel position affine in log(count).
    valid=counts>0
    fit=np.polyfit(np.log10(counts[valid]),coords[valid,5],1)
    err=float(np.max(np.abs(np.polyval(fit,np.log10(counts[valid]))-coords[valid,5])))
    hist.append({'label':label,'bins':80,'svg_log_height_residual_pt':err,'pass':err<1e-5})
coords=np.array([nums(groups[f'patch_{169+i}'].find('s:path',ns).get('d')) for i in range(70)])
counts,edges=np.histogram(1-p[y==1],bins=70)
fit=np.polyfit(counts,coords[:,5],1); err=float(np.max(np.abs(np.polyval(fit,counts)-coords[:,5])))
hist.append({'label':'fraud score 1-p','bins':70,'svg_linear_height_residual_pt':err,'pass':err<1e-5})
q=json.loads((OUT/'BLIND_RESULTS.json').read_text(encoding='utf-8'))['conformal']
vertical=[]
for name,g in groups.items():
    if name and name.startswith('line2d_'):
        path=g.find('s:path',ns)
        if path is not None and path.get('d'):
            v=nums(path.get('d'))
            if len(v)==4 and abs(v[0]-v[2])<1e-8: vertical.append(float(v[0]))
first=nums(groups['patch_3'].find('s:path',ns).get('d')); last=nums(groups['patch_82'].find('s:path',ns).get('d'))
x0=first[0]; x1=last[2]
boundaries=[x0+(x1-x0)*q['0']['q_linear'],x0+(x1-x0)*(1-q['1']['q_linear'])]
left=coords[0,0]; right=coords[-1,2]
boundaries.append(left+(right-left)*(q['1']['q_linear']-edges[0])/(edges[-1]-edges[0]))
res=[min(abs(v-x) for v in vertical) for x in boundaries]
grid=pd.read_csv(SRC/'grid_costs.csv',index_col=0).to_numpy()
tree=ET.parse(SRC/'06_luoi_mo_rong.svg')
mesh=next(g for g in tree.findall('.//s:g',ns) if g.get('id')=='QuadMesh_1')
actual=[re.search(r'fill: (#[0-9a-f]+)',node.get('style','fill: #000000')).group(1) for node in mesh]
expected=[colors.to_hex(c) for c in colormaps['Greys'](colors.LogNorm(vmin=grid.min(),vmax=grid.max())(grid)).reshape(-1,4)]
mismatches=sum(x!=z for x,z in zip(actual,expected))
mesh_coords=np.array([nums(node.get('d')) for node in mesh]).reshape(grid.shape+(10,))
table=pd.read_csv(SRC/'grid_costs.csv',index_col=0)
i,j=np.unravel_index(np.argmin(grid),grid.shape)
cell=mesh_coords[i,j]
center=[(cell[0]+cell[2])/2,(cell[1]+cell[5])/2]
marker=next(g for g in tree.findall('.//s:g',ns) if g.get('id')=='PathCollection_1').find('.//s:use',ns)
marker_xy=[float(marker.get('x')),float(marker.get('y'))]
marker_error=float(np.max(np.abs(np.array(center)-marker_xy)))
result={'histograms':hist,'probability_threshold_svg_error_pt':[float(x) for x in res],'threshold_pass':bool(max(res)<1e-5),'heatmap_cells':len(actual),'heatmap_color_mismatches':mismatches,'heatmap_pass':bool(len(actual)==grid.size and mismatches==0),'minimum_marker':{'cell':[i,j],'thresholds':[float(table.index[i]),float(table.columns[j])],'svg_xy':marker_xy,'cell_center':center,'error_pt':marker_error,'pass':marker_error<1e-5}}
serialized=json.dumps(result,indent=2,default=lambda x:x.item() if isinstance(x,np.generic) else x.tolist())
(OUT/'VECTOR_GEOMETRY_RESULTS.json').write_text(serialized,encoding='utf-8')
print(serialized)
