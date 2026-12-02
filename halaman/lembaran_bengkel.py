"""Menjana lembaran_bengkel_SBP.xlsx: draf bagi lembaran kerja bengkel (Google Sheet "Bengkel Kerja Pemetaan
Kurikulum Matematik & Matematik Tambahan Sekolah Berasrama Penuh"). Helaian TINGKATAN 1 hingga 5 dengan lajur
templat bengkel (A hingga E), lajur pembantu F dan G, input jam setahun, dan helaian Nota.
Dipanggil oleh bina.py. Perlukan openpyxl."""
import csv, os, re, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment

HDR = ['Tingkatan', 'Bidang', 'Tajuk', 'Anggaran Masa (jam)', 'Hubung kait dengan topik Matematik Tambahan']
# Jam minimum setahun. T4 dan T5: DSKP KSSM Matematik T4 dan 5 (112 jam). T1 hingga T3: DSKP tidak menyatakan;
# nilai lalai ialah andaian yang sama, untuk disahkan dengan Surat Pekeliling Ikhtisas semasa.
JAM = {1: (112, 'Andaian: DSKP Matematik T1 tidak menyatakan jam setahun. Nilai sama seperti T4 dan T5; sahkan dengan Surat Pekeliling Ikhtisas semasa.'),
       2: (112, 'Andaian: DSKP Matematik T2 tidak menyatakan jam setahun. Nilai sama seperti T4 dan T5; sahkan dengan Surat Pekeliling Ikhtisas semasa.'),
       3: (112, 'Andaian: DSKP Matematik T3 tidak menyatakan jam setahun. Nilai sama seperti T4 dan T5; sahkan dengan Surat Pekeliling Ikhtisas semasa.'),
       4: (112, 'Source: DSKP KSSM Matematik Tingkatan 4 dan 5, peruntukan masa minimum 112 jam setahun.'),
       5: (112, 'Source: DSKP KSSM Matematik Tingkatan 4 dan 5, peruntukan masa minimum 112 jam setahun.')}
HDR_FILL = PatternFill('solid', fgColor='1F3864'); HDR_FONT = Font(bold=True, color='FFFFFF', name='Arial')
HELP_FILL = PatternFill('solid', fgColor='EEF2F7'); IN_FONT = Font(color='0000FF', name='Arial', bold=True)
BASE = Font(name='Arial'); WRAP = Alignment(wrap_text=True, vertical='top'); THIN = Side(style='thin', color='BFBFBF')
RANK = {'kuat': 3, 'sederhana': 2, 'lemah': 1}


def _rd(induk, n):
    p = os.path.join(induk, n)
    if not os.path.exists(p): return []
    with open(p, encoding='utf-8-sig', newline='') as fh: return list(csv.DictReader(fh))


def _tajuk(s):
    s = s.strip().lower()
    kecil = {'dan', 'dalam', 'bagi', 'yang', 'satu', 'dua', 'tak', 'ke'}
    w = [x if (i and x in kecil) else x[:1].upper() + x[1:] for i, x in enumerate(s.split())]
    return ' '.join(w).replace('Kssm', 'KSSM')


def jana(induk, keluar):
    inv = []
    for f in ['inventori_M1.csv', 'inventori_M2_M3.csv', 'inventori_M4_M5.csv', 'inventori_AM4_AM5.csv']:
        inv += _rd(induk, f)
    kel = {k['id_sk']: k for k in _rd(induk, 'kelompok_topikal.csv')}
    pau = _rd(induk, 'pautan_AM4.csv') + _rd(induk, 'pautan_AM5.csv')
    babtajuk = {}
    for r in inv:
        babtajuk[(r['id_nod'].split('-')[0], int(r['bab_no']))] = r['bab_tajuk']
    sk_of = lambda i: re.sub(r'-SP(\d+\.\d+)\.\d+$', r'-SK\1', i)

    wb = Workbook(); wb.remove(wb.active)
    for t in range(1, 6):
        doc = 'M%d' % t
        babs = sorted({int(r['bab_no']) for r in inv if r['id_nod'].startswith(doc + '-')})
        ws = wb.create_sheet('TINGKATAN %d' % t)
        ws.append(HDR + ['Bilangan SP', 'Asas hubung kait'])
        rows = []
        for b in babs:
            sps = [r for r in inv if r['id_nod'].startswith('%s-B%d-' % (doc, b))]
            sk0 = sk_of(sps[0]['id_nod'])
            bid = kel.get(sk0, {}).get('bidang_dskp', '')
            # Hubung kait: pautan daripada SP tajuk ini ke bab AM
            agg = {}
            for l in pau:
                if l['nod_sumber'].startswith('%s-B%d-' % (doc, b)):
                    tg = l['nod_sasaran'].split('-')
                    key = (tg[0], int(tg[1][1:]))
                    a = agg.setdefault(key, {'n': 0, 'jenis': set(), 'kuat': 0})
                    a['n'] += 1; a['jenis'].add(l['jenis']); a['kuat'] = max(a['kuat'], RANK.get(l['kekuatan'], 0))
            parts = []
            for (d, bb), a in sorted(agg.items(), key=lambda x: (-x[1]['kuat'], -x[1]['n'], x[0])):
                kk = {3: 'kuat', 2: 'sederhana', 1: 'lemah'}.get(a['kuat'], '')
                parts.append('%s %s (%s; %d pautan, paling %s)' % (d, _tajuk(babtajuk.get((d, bb), '')), ', '.join(sorted(a['jenis'])), a['n'], kk))
            hk = '; '.join(parts) if parts else 'Tiada pautan ke Matematik Tambahan dalam data'
            rows.append([t, bid, '%d. %s' % (b, _tajuk(babtajuk[(doc, b)])), None, hk, len(sps), '[INFERENS] daripada %d pautan dalam pautan_AM4.csv dan pautan_AM5.csv' % sum(a['n'] for a in agg.values()) if parts else ''])
        n0, n1 = 2, 1 + len(rows)
        for i, r in enumerate(rows):
            rr = n0 + i
            r[3] = '=ROUND($J$2*F%d/SUM($F$%d:$F$%d),0)' % (rr, n0, n1)
            ws.append(r)
        tot = n1 + 1
        ws.cell(row=tot, column=3, value='Jumlah')
        ws.cell(row=tot, column=4, value='=SUM(D%d:D%d)' % (n0, n1))
        ws.cell(row=tot, column=6, value='=SUM(F%d:F%d)' % (n0, n1))
        # Input
        ws['I1'] = 'Input'; ws['I2'] = 'Jam minimum setahun'; ws['J1'] = 'Nilai'
        ws['J2'] = JAM[t][0]; ws['J2'].font = IN_FONT
        ws['J2'].comment = Comment(JAM[t][1], 'bina.py')
        ws['I3'] = 'Kaedah'; ws['J3'] = 'Anggaran Masa = jam setahun x (SP tajuk / jumlah SP tingkatan), dibundarkan. Cadangan [INFERENS]; panel boleh tulis ganti.'
        ws['I4'] = 'Sel biru'; ws['J4'] = 'input yang boleh diubah'
        # Gaya
        for c in ws[1]:
            c.fill = HDR_FILL; c.font = HDR_FONT; c.alignment = Alignment(wrap_text=True, vertical='center')
        for row in ws.iter_rows(min_row=2, max_row=tot, max_col=7):
            for c in row:
                c.alignment = WRAP; c.border = Border(bottom=THIN)
                if c.font != IN_FONT: c.font = BASE
        for row in ws.iter_rows(min_row=2, max_row=tot, min_col=6, max_col=7):
            for c in row: c.fill = HELP_FILL
        for c in ws[tot]: c.font = Font(bold=True, name='Arial')
        for col in ('I', 'J'):
            for r in range(1, 5): ws['%s%d' % (col, r)].alignment = WRAP
        ws['I1'].font = Font(bold=True, name='Arial'); ws['J1'].font = Font(bold=True, name='Arial')
        widths = {'A': 10, 'B': 26, 'C': 40, 'D': 12, 'E': 80, 'F': 11, 'G': 30, 'H': 3, 'I': 20, 'J': 46}
        for k, v in widths.items(): ws.column_dimensions[k].width = v
        ws.freeze_panes = 'A2'
    # Nota
    ws = wb.create_sheet('Nota')
    nota = [
        ('Lembaran kerja bengkel: draf pra-isi', True),
        ('Dijana daripada data projek Pemetaan Topikal Matematik pada %s.' % datetime.date.today().strftime('%d/%m/%Y'), False),
        ('', False),
        ('Lajur A hingga E mengikut templat bengkel. Lajur F (Bilangan SP) dan G (Asas hubung kait) ialah lajur pembantu berlatar kelabu.', False),
        ('Tingkatan, Bidang, Tajuk: [DSKP]. Bidang ialah Bidang Pembelajaran DSKP Matematik bagi bab itu.', False),
        ('Anggaran Masa (jam): cadangan [INFERENS]. DSKP tidak memberi jam bagi setiap tajuk. Formula membahagi jam setahun (sel J2, biru) mengikut bilangan SP tajuk. Jam setahun T4 dan T5 = 112 jam (DSKP KSSM Matematik T4 dan 5). DSKP T1 hingga T3 tidak menyatakan jam setahun; nilai 112 ialah andaian untuk disahkan. Bilangan SP ialah proksi kandungan, bukan ukuran masa sebenar; panel patut menyemak dan menulis ganti.', False),
        ('Hubung kait dengan topik Matematik Tambahan: [INFERENS] daripada fail pautan projek. Bagi setiap bab Matematik Tambahan: jenis hubungan (SAMBUNGAN, GENERALISASI, ALAT, NOTASI), bilangan pautan, dan kekuatan paling tinggi. Disusun mengikut kekuatan dan bilangan.', False),
        ('Pautan projek belum diaudit sepenuhnya. Pautan berkeyakinan rendah turut dikira.', False),
        ('', False),
        ('Import ke Google Sheet: Fail > Import > Muat naik, pilih "Sisipkan helaian baharu" atau "Gantikan hamparan".', False),
    ]
    ws.column_dimensions['A'].width = 120
    for i, (s, b) in enumerate(nota, 1):
        c = ws.cell(row=i, column=1, value=s); c.alignment = WRAP; c.font = Font(bold=b, size=14 if b else 11, name='Arial')
    wb.save(keluar)
    return keluar
