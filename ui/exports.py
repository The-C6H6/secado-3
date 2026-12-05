from io import BytesIO
import pandas as pd

def safe_text(value):
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@','\t','\r')):
        return "'"+value
    return value

def safe_frame(rows):
    return pd.DataFrame(rows).drop(columns=['dp_a','dp_b'],errors='ignore').map(safe_text)

def export_csv(rows):
    return safe_frame(rows).to_csv(index=False).encode('utf-8-sig')

def export_excel(tables,metadata):
    from ui.excel_model import PARAMETERS, export_model_excel
    if all(key in metadata for key in PARAMETERS):
        return export_model_excel(tables,metadata)
    buffer=BytesIO()
    with pd.ExcelWriter(buffer,engine='openpyxl') as writer:
        safe_frame([{'parámetro':k,'valor':str(v)} for k,v in metadata.items()]).to_excel(writer,sheet_name='entradas',index=False)
        for name,rows in tables.items():
            if rows:
                safe_frame(rows).to_excel(writer,sheet_name=name[:31],index=False)
    return buffer.getvalue()
