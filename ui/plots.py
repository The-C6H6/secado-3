import plotly.graph_objects as go
from ui.components import TABLE_LABELS

COLORS=['#126B73','#B45309','#475569','#9F1239']
LABELS={'theta':'θ definido [adimensional]','phi':'φ = NP/NF [adimensional]','y_pa':'Pureza yPA [fracción molar]','x_ra':'Retentado xRA [fracción molar]','n_p':'NP [lbmol/h]','n_a':'NA [lbmol/h]','n_r':'NR [lbmol/h]','alpha_ab':'α efectivo [adimensional]','area':'Área [ft²]','recovery':'Recuperación de A [fracción]','objective':'J [lbmol/h]','derivative':'dJ/dφ [lbmol/h]','stage':'Etapa','enrichment':'yPA − z [fracción molar]'}
LABELS.update({k:TABLE_LABELS[k] for k in LABELS if k in TABLE_LABELS})
LABELS['enrichment']='y_PA − x_FA [fracción molar]'
LABELS.update(reference='N_P·x_FA [lbmol/h]',second='d²J/dφ² [lbmol/h]',
              gain='y_PA − x_FA [adimensional]',loss='Pérdida marginal de pureza [adimensional]')

def curves(rows,x,ys,title,ylabel=None,reference=None,selected=None):
    fig=go.Figure()
    for i,y in enumerate(ys):
        fig.add_trace(go.Scatter(x=[r[x] for r in rows],y=[r.get(y) for r in rows],name=LABELS.get(y,y),mode='lines+markers',line=dict(color=COLORS[i%4],dash='solid' if i%2==0 else 'dash'),marker=dict(size=5,symbol='circle' if i%2==0 else 'diamond'),hovertemplate='%{x:.6g}<br>%{y:.6g}<extra>%{fullData.name}</extra>'))
    if reference is not None:
        fig.add_hline(y=reference,line_dash='dot',annotation_text=f'Referencia: {reference:.6g}')
    if selected:
        fig.add_trace(go.Scatter(x=[selected[0]],y=[selected[1]],mode='markers',marker=dict(size=13,color='#9F1239',symbol='star'),name='Punto seleccionado'))
    fig.update_layout(title=title,xaxis_title=LABELS.get(x,x),yaxis_title=ylabel or LABELS.get(ys[0],ys[0]),height=370,margin=dict(l=20,r=20,t=65,b=30),legend=dict(orientation='h',y=-.25),paper_bgcolor='#FAFAF7',plot_bgcolor='#FAFAF7',font=dict(color='#182B34'))
    return fig

def sankey(stages,component=False,recompress=True):
    labels=['Alimentación']; sources=[]; targets=[]; values=[]
    previous=0
    for i,s in enumerate(stages):
        stage=len(labels); labels.append(f'Membrana {i+1}')
        reject=len(labels); labels.append(f'Retentado {i+1}')
        product=len(labels); labels.append('Producto final' if i==len(stages)-1 else (f'Permeado {i+1} · recompresión' if recompress else f'Permeado {i+1}'))
        sources.extend([previous,stage,stage]); targets.extend([stage,reject,product])
        values.extend([s.n_f*s.z if component else s.n_f,s.n_r*s.x_ra if component else s.n_r,s.n_a if component else s.n_p])
        previous=product
    fig=go.Figure(go.Sankey(node=dict(label=labels,pad=20,color='#126B73'),link=dict(source=sources,target=targets,value=values)))
    fig.update_layout(title=f'Balance de {"A" if component else "flujo total"} [lbmol/h]',height=360,margin=dict(l=15,r=15,t=55,b=15),paper_bgcolor='#FAFAF7')
    return fig
