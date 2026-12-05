import pandas as pd
from core.units import convert_flow
from core.notation import TEXT

TABLE_LABELS={'theta':'θ definido','phi':'φ = NP/NF','y_pa':'yPA [fracción]','x_ra':'xRA [fracción]','alpha_ab':'α efectivo','n_p':'NP [lbmol/h]','n_a':'NA [lbmol/h]','area':'Área [ft²]','n_r':'NR [lbmol/h]','n_b':'NB [lbmol/h]','recovery':'Recuperación A','objective':'J [lbmol/h]','dp_a':'ΔpA [psia]','dp_b':'ΔpB [psia]','residual':'Residuo máximo','status':'Estado','branch':'Rama','evaluations':'Evaluaciones','method':'Método','n_f':'NF [lbmol/h]','z':'z alimentación','area_b':'Área por B [ft²]'}
TABLE_LABELS.update({k:TEXT[k]+suffix for keys,suffix in [
    (('n_f','n_p','n_r','n_a','n_b'),' [lbmol/h]'),
    (('z','y_pa','x_ra'),' [fracción]'),(('area','area_b'),' [ft²]'),
    (('p_r','p_p','dp_a','dp_b'),' [psia]'),(('alpha_ab',),' [adimensional]')]
    for k in keys})
TABLE_LABELS['phi']='φ = N_P/N_F'

def display_frame(rows, flow_unit='lbmol/h', area_unit='ft²'):
    frame=pd.DataFrame(rows).drop(columns=['dp_a','dp_b','area_b','method'],errors='ignore')
    show_index='stage' in frame
    if show_index:
        frame=frame.set_index('stage').rename_axis(None)
        frame=frame.drop(columns=['residual','evaluations','status'],errors='ignore')
    labels=dict(TABLE_LABELS)
    for column in ('n_f','n_p','n_r','n_a','n_b','objective'):
        if column in frame:
            frame[column]=frame[column]*convert_flow(1,'lbmol/h',flow_unit)
            labels[column]=labels[column].replace('lbmol/h',flow_unit)
    for column in ('area','area_b'):
        if column in frame and area_unit=='m²':
            frame[column]=frame[column]*.3048**2
            labels[column]=labels[column].replace('ft²','m²')
    first=['theta','y_pa','x_ra','alpha_ab','n_p','n_a','area','phi','branch','status']
    columns=[c for c in first if c in frame]+[c for c in frame if c not in first]
    display=frame[columns].rename(columns=labels)
    return display, show_index
