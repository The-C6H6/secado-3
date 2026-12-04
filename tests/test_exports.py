from io import BytesIO
from openpyxl import load_workbook
from ui.exports import export_excel, export_csv

def test_export_metadata_and_formula_escape():
    data={'resultados':[{'name':'=HYPERLINK("x")','value':2}]}
    output=export_excel(data,{'run_id':'abc','model_version':'0.1.0'})
    book=load_workbook(BytesIO(output))
    assert 'entradas' in book.sheetnames
    assert book['resultados']['A2'].value.startswith("'")
    assert b"'=HYPERLINK" in export_csv(data['resultados'])
