"""таблица слепых зон для писем и приложения: 25 мест очереди и все отметки без поста рядом"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from decimal import Decimal, ROUND_HALF_UP
r0 = lambda v: int(Decimal(repr(round(float(v), 6))).quantize(Decimal('1'), ROUND_HALF_UP))
r1 = lambda v: float(Decimal(repr(round(float(v), 6))).quantize(Decimal('0.1'), ROUND_HALF_UP))
def main(d, F, X, path):
    INK, HEAD, MUTE = 'FF12161B', 'FF14324F', 'FF5B6B7A'; ln = Side(style='thin', color='FFD5DDE5'); fn = lambda **k: Font(name='Calibri', **{**dict(size=11, color=INK), **k})
    z = d[d.main & d.ok & (d.pk > 15)].copy(); z['wt'] = (z.Mrc - z.err) * z['pop'] / 100
    q = z[(z['pop'] >= 3000) & (z.ns >= 5)].sort_values('wt', ascending=False); rest = z.drop(q.index).sort_values('wt', ascending=False)
    assert len(q) == F['blind']['n'] and int(q['pop'].sum()) == F['blind']['people'] and len(z) == F['blind']['n_all'], (len(q), len(z))
    assert [s.replace('Посёлок ', '') for s in q.ru][:10] == [r['ru'] for r in X['prio']][:10], list(q.ru)[:10]
    H = ['№', 'Населённый пункт', 'Область', 'Жителей', 'След людей, %', 'Погрешность, ±', 'Всё потемнение, %', 'Ясных снимков', 'До поста, км', 'Широта', 'Долгота']
    W = [6, 27, 30, 12, 12, 14, 14, 12, 12, 12, 12]; wb = openpyxl.Workbook()
    def sheet(ws, title, sub, t, note=None):
        ws['A1'] = title; ws['A1'].font = fn(size=18, bold=True, color=HEAD); ws.row_dimensions[1].height = 28; ws['A2'] = sub; ws['A2'].font = fn(color=MUTE)
        for j, h in enumerate(H, 1): c = ws.cell(4, j, h); c.font = fn(bold=True, color=HEAD); c.fill = PatternFill('solid', fgColor='FFE6EDF4'); c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='left' if j in (2, 3) else 'center'); ws.column_dimensions[openpyxl.utils.get_column_letter(j)].width = W[j - 1]
        ws.row_dimensions[4].height = 34
        for i, r in enumerate(t.itertuples(), 1):
            v = [i, r.ru.replace('Посёлок ', ''), r.reg_ru, int(r.pop) if r.pop == r.pop else 'нет данных', r1(r.Mrc), r1(r.err), r1(r.Mc), int(r.ns), r0(r.pk), round(float(r.lat), 4), round(float(r.lon), 4)]
            for j, x in enumerate(v, 1):
                c = ws.cell(4 + i, j, x); c.font = fn(bold=j == 2); c.border = Border(bottom=ln); c.alignment = Alignment(horizontal='left' if j in (2, 3) else 'center'); c.number_format = {4: '# ##0', 5: '0.0', 6: '0.0', 7: '0.0', 10: '0.0000', 11: '0.0000'}.get(j, 'General')
        ws.freeze_panes = 'C5'; ws.auto_filter.ref = f'A4:K{4 + len(t)}'; ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = 9; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True); ws.print_title_rows = '4:4'
    ws = wb.active; ws.title = 'Очередь'; sheet(ws, 'Слепые зоны: где проверить снег в первую очередь', f"{len(q)} мест от 3000 жителей, всего {f'{int(q["pop"].sum()):,}'.replace(',', chr(160))} человек. След людей найден, поста Казгидромета нет ближе 15 км." , q)
    sheet(wb.create_sheet('Остальные отметки'), 'Остальные места с найденным следом без поста рядом', f'{len(rest)} места: меньше 3000 жителей или меньше пяти ясных снимков. У сёл до 500 жителей случайной может быть примерно каждая вторая отметка.', rest)
    w = wb.create_sheet('Как читать'); w.column_dimensions['A'].width = 26; w.column_dimensions['B'].width = 100; w['A1'] = 'Как читать таблицу'; w['A1'].font = fn(size=18, bold=True, color=HEAD); w.row_dimensions[1].height = 28
    T = [('Что это', 'Места, где снег у окраины зимой темнее чистого, а поста Казгидромета рядом нет. Это повод взять пробы, а не доказательство загрязнения.'),
         ('Слепая зона', 'Живёт не меньше 3000 человек, след людей найден не меньше чем по пяти ясным снимкам, до ближайшего поста Казгидромета больше 15 км.'), ('След людей, %', 'Насколько снег в 0,3–3 км от окраины темнее снега удалённой степи после вычета природной темноты (кустарник, рельеф).'), ('Всё потемнение, %', 'То же до вычета природной темноты.'),
         ('Погрешность', 'В 95 % случаев на безлюдной земле ошибка меньше этого числа. В таблицу попали только места, где след больше погрешности.'), ('Порядок', 'След за вычетом погрешности, умноженный на число жителей.'),
         ('До поста, км', 'Расстояние до ближайшего населённого пункта с постом Казгидромета, ноябрь 2026 года.'), ('Снимки', 'Copernicus Sentinel-2, январь – март 2022–2026 годов.'), ('Чего таблица не говорит', 'Она не называет вещества, их концентрацию в воздухе и виновника. Нужны пробы снега и замеры воздуха.')]
    for i, (a, b) in enumerate(T, 3):
        w.cell(i, 1, a).font = fn(bold=True); w.cell(i, 2, b).font = fn()
        for j in (1, 2): w.cell(i, j).alignment = Alignment(wrap_text=True, vertical='top'); w.cell(i, j).border = Border(bottom=ln)
    wb.properties.creator = 'AqQar'; wb.properties.title = 'Слепые зоны'; wb.save(path); return len(q), len(rest)
