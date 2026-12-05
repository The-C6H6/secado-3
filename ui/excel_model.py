"""Native Excel balances at exported cuts; optimization remains a Python task."""
from io import BytesIO
import json
import math

from openpyxl import Workbook
from openpyxl.chart import ScatterChart, Reference, Series
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties

from core.units import convert_flow
from ui.table_schema import display_frame, TABLE_LABELS


RESULT_HIDDEN = {'z','n_f','status','branch','objective','dp_a','dp_b','residual','evaluations','method'}
FIELDS = ['stage','theta','phi','n_f','z','p_r','p_p','pm_a','pm_b','thickness',
          'r','selectivity','q','a','b','y_pa','c','x_ra','n_p','n_r','n_a','n_b',
          'area','alpha_ab','recovery','objective','cumulative_recovery','cumulative_area','scale','target']
PARAMETERS = {'z':'x_FA [fracción]','n_f':'N_F [lbmol/h]','p_f':'P_F [psia]',
              'p_r':'P_R [psia]','p_p':'P_P [psia]','temperature':'Temperatura [°F] (informativa)',
              'pm_a':'PM_A [lbmol·ft/(h·ft²·psia)]','pm_b':'PM_B [lbmol·ft/(h·ft²·psia)]',
              'thickness':'l_M [ft]'}


def literal(value):
    if isinstance(value, str) and value.lstrip().startswith(('=','+','-','@','\t','\r')):
        return "'"+value
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def structured(value):
    return json.loads(value) if isinstance(value, str) else value


def export_model_excel(tables, metadata):
    book = Workbook()
    inputs = book.active
    inputs.title = 'entradas'
    inputs.append(['Dato de entrada', 'Valor', 'Origen / alcance'])
    refs = {}
    for key, label in PARAMETERS.items():
        inputs.append([label, metadata[key], 'Dato del problema; editable'])
        refs[key] = f"'entradas'!$B${inputs.max_row}"
    target = metadata.get('cascade_target', structured(metadata.get('cascade_config', {})).get('target', .6))
    inputs.append(['Pureza objetivo [fracción]', target, 'Referencia gráfica; no agrega etapas automáticamente'])
    target_ref = f"'entradas'!$B${inputs.max_row}"
    inputs.append(['Uso', 'Azul: valores editables. Negro: fórmulas de Excel.'])
    inputs.append(['Alcance', 'Excel recalcula balances, composiciones y área para los cortes y etapas exportados.'])
    inputs.append(['Optimización y cortes personalizados', 'φ se importa del solucionador. Cambiar entradas no vuelve a optimizar ni resuelve el corte personalizado.'])
    inputs.append(['Dominio físico', '0 < x_FA, φ < 1; N_F > 0; 0 ≤ P_P < P_R; PM_A ≥ PM_B > 0; l_M > 0. Fuera del dominio se muestra #N/A.'])
    inputs.append(['Filas sin solución', 'Se conservan vacías: requieren resolver nuevamente en la aplicación.'])
    for key, value in metadata.items():
        if key not in PARAMETERS:
            inputs.append([literal(key), literal(str(value)), 'Contexto de la corrida exportada'])

    flow_unit = metadata.get('display_flow', 'lbmol/h')
    area_unit = metadata.get('display_area', 'ft²')
    flow_factor = convert_flow(1, 'lbmol/h', flow_unit)
    area_factor = .3048**2 if area_unit == 'm²' else 1
    conventional = metadata.get('cut', 'n_p/n_f').replace(' ', '') in ('n_p/n_f', 'theta=n_p/n_f')
    conditions = structured(metadata.get('cascade_stage_conditions', []))
    for name, original in tables.items():
        if not original:
            continue
        cascade = name == 'cascada'
        rows = [{k:v for k,v in row.items() if name != 'resultados' or k not in RESULT_HIDDEN} for row in original]
        display, indexed = display_frame(rows, flow_unit, area_unit)
        # Obtain keys through the same transformation without depending on translated labels.
        keys_frame, _ = display_frame(rows)
        reverse = {v:k for k,v in TABLE_LABELS.items()}
        keys = [reverse.get(c,c) for c in keys_frame.columns]
        output = book.create_sheet(name)
        output.append(([None] if indexed else []) + list(display.columns))
        calc = book.create_sheet('cálculo '+name)
        calc.append(FIELDS)
        for index, row in enumerate(original, 2):
            valid = row.get('status', 'válido') == 'válido' and 'phi' in row
            calc.cell(index, 1, index-1)
            local = dict(refs)
            if cascade and index-2 < len(conditions):
                for key, value in conditions[index-2].items():
                    if key in PARAMETERS:
                        inputs.append([f'Etapa {index-1}: {PARAMETERS[key]}', value, 'Condición específica editable'])
                        local[key] = f"'entradas'!$B${inputs.max_row}"
            for key in ('theta', 'phi'):
                inputs.append([f'{name}, fila {index-1}: {key}', literal(row.get(key)),
                               'Corte importado; no se vuelve a optimizar' if name != 'resultados' or not conventional else 'Corte editable'])
                local[key] = f"'entradas'!$B${inputs.max_row}"
            i = index
            formulas = {
                'B':f'={local["theta"]}', 'C':f'={local["phi"]}',
                'D':f'={local["n_f"]}', 'E':f'={local["z"]}',
                'F':f'={local["p_r"]}', 'G':f'={local["p_p"]}',
                'H':f'={local["pm_a"]}', 'I':f'={local["pm_b"]}', 'J':f'={local["thickness"]}',
                'K':f'=G{i}/F{i}', 'L':f'=H{i}/I{i}', 'M':f'=K{i}+(1-K{i})*C{i}',
                'N':f'=(L{i}-1)*M{i}', 'O':f'=1+(L{i}-1)*(E{i}+M{i})', 'Q':f'=L{i}*E{i}',
                'AC':f'=MAX(ABS(N{i}),ABS(O{i}),ABS(Q{i}))',
                'P':f'=IF(AND(E{i}>0,E{i}<1,C{i}>0,C{i}<1,D{i}>0,G{i}>=0,F{i}>G{i},H{i}>=I{i},I{i}>0,J{i}>0),2*(Q{i}/AC{i})/(O{i}/AC{i}+SQRT((O{i}/AC{i})^2-4*(N{i}/AC{i})*(Q{i}/AC{i}))),NA())',
                'R':f'=K{i}*P{i}+(1-K{i})*P{i}/(L{i}-(L{i}-1)*P{i})',
                'S':f'=D{i}*C{i}', 'T':f'=D{i}*(1-C{i})', 'U':f'=S{i}*P{i}', 'V':f'=S{i}*(1-P{i})',
                'W':f'=U{i}*J{i}/(H{i}*(R{i}*F{i}-P{i}*G{i}))',
                'X':f'=P{i}*(1-R{i})/(R{i}*(1-P{i}))', 'Y':f'=U{i}/(D{i}*E{i})',
                'Z':f'=S{i}*(P{i}-E{i})', 'AA':f'=U{i}/($D$2*$E$2)', 'AB':f'=SUM(W$2:W{i})',
                'AD':f'={target_ref}',
            }
            if name == 'resultados' and conventional:
                formulas['C'] = f'=B{i}'
            if cascade:
                formulas['B'] = f'=C{i}'
                if i > 2:
                    formulas.update(D=f'=S{i-1}', E=f'=P{i-1}')
            if valid:
                for column, formula in formulas.items():
                    calc[f'{column}{i}'] = formula
            for column, key in enumerate((['stage'] if indexed else [])+keys, 1):
                cell = output.cell(i, column)
                if key in FIELDS and valid:
                    ref = get_column_letter(FIELDS.index(key)+1)
                    factor = flow_factor if key in ('n_f','n_p','n_r','n_a','n_b','objective') else area_factor if key == 'area' else 1
                    cell.value = f"='{calc.title}'!{ref}{i}" + (f'*{factor:.16g}' if factor != 1 else '')
                else:
                    cell.value = literal(row.get(key))
                    if cell.value is not None:
                        cell.comment = Comment('Valor importado de la aplicación; no se recalcula en Excel.', 'Membranas')
        if cascade:
            add_cascade_charts(book, output, calc, (['stage'] if indexed else [])+keys, flow_unit)

    precision = int(metadata.get('display_precision', 6))
    for sheet in book:
        sheet.freeze_panes = 'B2'
        sheet.sheet_view.showGridLines = False
        for cell in sheet[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='126B73')
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(color='172D35' if cell.data_type == 'f' else '2456A6')
                cell.number_format = '0.'+'0'*precision if precision else '0'
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = min(48, max(18, len(str(column[0].value or 'Etapa'))+3))
        if sheet.title.startswith('cálculo '):
            sheet.sheet_state = 'hidden'
    inputs.column_dimensions['A'].width = 48
    inputs.column_dimensions['B'].width = 75
    inputs.column_dimensions['C'].width = 65
    for row in inputs.iter_rows(min_row=2):
        row[1].number_format = '0.###############E+00' if isinstance(row[1].value, (float,int)) and 0 < abs(row[1].value) < .0001 else 'General'
    book.calculation = CalcProperties(calcMode='auto', fullCalcOnLoad=True)
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def add_cascade_charts(book, output, calc, keys, flow_unit):
    sheet = book.create_sheet('gráficas cascada')
    x = Reference(output, min_col=keys.index('stage')+1, min_row=2, max_row=output.max_row)
    specs = [('y_pa','Pureza alcanzada en cada etapa','y_PA [fracción]'),
             ('n_p','Pérdida de caudal al enriquecer',f'N_P [{flow_unit}]'),
             ('cumulative_recovery','Recuperación global acumulada','Recuperación de A [fracción]'),
             ('cumulative_area','Superficie total acumulada','Área [ft²]')]
    for position, (key,title,label) in enumerate(specs):
        chart = ScatterChart()
        chart.title = title
        chart.x_axis.title = 'Etapa'
        chart.y_axis.title = label
        chart.scatterStyle = 'lineMarker'
        chart.width, chart.height = 27, 12
        chart.layout = Layout(manualLayout=ManualLayout(x=.12, y=.12, w=.72, h=.70))
        chart.title.overlay = False
        chart.legend.position = 'b'
        chart.legend.overlay = False
        chart.x_axis.majorUnit = 1
        chart.x_axis.delete = False
        chart.y_axis.delete = False
        chart.x_axis.tickLblPos = 'low'
        chart.y_axis.tickLblPos = 'low'
        chart.x_axis.numFmt = '0'
        chart.y_axis.numFmt = '#,##0.00'
        chart.x_axis.majorGridlines = None
        chart.y_axis.majorGridlines = ChartLines(spPr=GraphicalProperties())
        chart.y_axis.majorGridlines.spPr.line.solidFill = 'DDE5E5'
        y = Reference(output, min_col=keys.index(key)+1, min_row=2, max_row=output.max_row)
        series = Series(y, x, title=label)
        series.graphicalProperties.line.solidFill = '126B73'
        series.marker.symbol = 'circle'
        series.marker.size = 5
        series.marker.graphicalProperties.solidFill = '126B73'
        series.marker.graphicalProperties.line.solidFill = '126B73'
        chart.series.append(series)
        if position == 0:
            reference = Series(Reference(calc,min_col=30,min_row=2,max_row=calc.max_row), x, title='Pureza objetivo')
            reference.graphicalProperties.line.solidFill = '172D35'
            reference.graphicalProperties.line.prstDash = 'sysDot'
            reference.marker.symbol = 'none'
            chart.series.append(reference)
            chart.visible_cells_only = False
        else:
            chart.legend = None
        sheet.add_chart(chart, f'A{1+position*25}')
