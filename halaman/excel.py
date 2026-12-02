"""Menjana pemetaan_topikal.xlsx daripada CSV projek. Dipanggil oleh bina.py.
Hanya openpyxl (tiada rangkaian)."""
import csv, os, re, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

COLS = ['M1', 'M2', 'M3', 'M4', 'AM4', 'M5', 'AM5']
TT = {'M1': 1, 'M2': 2, 'M3': 3, 'M4': 4, 'AM4': 4, 'M5': 5, 'AM5': 5}
HDR_FILL = PatternFill('solid', fgColor='1D5F8F')
HDR_FONT = Font(bold=True, color='FFFFFF')
M_FILL = PatternFill('solid', fgColor='E1EDF6')
AM_FILL = PatternFill('solid', fgColor='FBE8DA')
DK_FILL = PatternFill('solid', fgColor='DCF3EA')
FLAG_FILL = PatternFill('solid', fgColor='FFF1BD')
KESAN_FILL = {'terputus': PatternFill('solid', fgColor='F8D7D4'), 'dilemahkan': FLAG_FILL,
              'perlu semak': PatternFill('solid', fgColor='EEEEEE'), 'kekal': DK_FILL}
THIN = Side(style='thin', color='C8D1D9')
WRAP = Alignment(wrap_text=True, vertical='top')


def _baca(induk, nama):
    p = os.path.join(induk, nama)
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def _nilai(v):
    if isinstance(v, str) and v[:1] in ('=', '+', '-', '@') and len(v) > 1 and not re.match(r'^-?\d', v):
        return "'" + v  # elak ditafsir sebagai formula
    return v


def _helaian(wb, nama, baris, lajur=None, lebar=None, isi=None):
    ws = wb.create_sheet(nama[:31])
    if not baris:
        ws.append(['Tiada data'])
        return ws
    lajur = lajur or list(baris[0].keys())
    ws.append(lajur)
    for r in baris:
        ws.append([_nilai(r.get(k, '')) for k in lajur])
    for c in ws[1]:
        c.fill = HDR_FILL; c.font = HDR_FONT; c.alignment = Alignment(wrap_text=True, vertical='center')
    ws.freeze_panes = 'B2'
    ws.auto_filter.ref = ws.dimensions
    for i, k in enumerate(lajur, 1):
        mx = max([len(str(k))] + [len(str(r.get(k, ''))) for r in baris[:400]])
        w = (lebar or {}).get(k) or min(60, max(10, mx * 0.9 if mx < 40 else 50))
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = WRAP; c.border = Border(bottom=THIN)
    if isi:
        isi(ws, lajur)
    return ws


PB_COLS = ['M1', 'M2', 'M3', 'M4', 'M5', 'AM4', 'AM5']


AM_KE_BENGKEL = {'Algebra': 'Perkaitan dan Algebra', 'Kalkulus': 'Perkaitan dan Algebra', 'Geometri': 'Sukatan dan Geometri',
                 'Trigonometri': 'Sukatan dan Geometri', 'Statistik': 'Statistik dan Kebarangkalian'}
BK_ORDER = ['Nombor dan Operasi', 'Perkaitan dan Algebra', 'Sukatan dan Geometri', 'Statistik dan Kebarangkalian', 'Matematik Diskret']


def bidang_sk(k, lensa):
    """Bidang SK menurut lensa. 'bk': SK Matematik ikut bidang_dskp (aras bab); SK AM ikut padanan bidang DSKP AM. 'am': lajur bidang."""
    if lensa == 'am':
        return k.get('bidang', '(tiada)')
    d = k.get('bidang_dskp', '')
    if k.get('id_sk', '').startswith('AM'):
        return AM_KE_BENGKEL.get(d.split(' (')[0], d)
    return d or '(tiada)'


def pemberatan(inv, kel, lensa='am'):
    """Bilangan SP mengikut bidang dan tingkatan (proksi pemberatan, [INFERENS])."""
    K = {k['id_sk']: k for k in kel}
    c, tot = {}, {x: 0 for x in PB_COLS}
    for r in inv:
        s = re.sub(r'-SP(\d+\.\d+)\.\d+$', r'-SK\1', r['id_nod'])
        col = s.split('-')[0]
        b = bidang_sk(K.get(s, {}), lensa)
        c[(b, col)] = c.get((b, col), 0) + 1
        tot[col] = tot.get(col, 0) + 1
    bid = [b for b in BK_ORDER if any(k2[0] == b for k2 in c)] if lensa == 'bk' else []
    for k in kel:
        b = bidang_sk(k, lensa)
        if b not in bid: bid.append(b)
    return bid, c, tot


def jana(induk, keluar):
    rd = lambda n: _baca(induk, n) or []
    inv = []
    for f in ['inventori_M1.csv', 'inventori_M2_M3.csv', 'inventori_M4_M5.csv', 'inventori_AM4_AM5.csv']:
        inv += rd(f)
    kel = rd('kelompok_topikal.csv'); mx = rd('matriks_topikal.csv'); pau = rd('pautan_AM4.csv') + rd('pautan_AM5.csv')
    dkst = rd('kelompok_DK27_M1.csv'); dksp = rd('inventori_DK27_M1.csv'); waris = rd('pautan_warisan_DK27.csv')
    lama = rd('pemetaan_M1_lama_ke_DK27.csv'); dari = rd('pemetaan_M1_DK27_dari_lama.csv')
    K = {k['id_sk']: k for k in kel}
    spid = {r['id_nod'] for r in inv}

    def sko(i):
        m = re.match(r'^(.*-B\d+)-SP(\d+\.\d+)\.\d+$', i)
        return m.group(1) + '-SK' + m.group(2) if m else None

    # Penanda rantaian (takrif sama dengan halaman)
    rows = []
    for r in mx:
        cells = {c: [s.strip().split()[0] for s in r[c].split(';') if s.strip()] for c in COLS}
        mine = {s for c in COLS for s in cells[c]}
        mprim = sum(len(cells[c]) for c in COLS if c[0] == 'M')
        anch = [l for l in pau if sko(l['nod_sasaran']) in mine and l['nod_sumber'] in spid and not l['nod_sumber'].startswith('AM')
                and l['kekuatan'] == 'kuat' and l['jenis'] in ('SAMBUNGAN', 'GENERALISASI', 'NOTASI')]
        occ = sorted({TT[c] for c in COLS if cells[c]})
        gaps = [x for a, b in zip(occ, occ[1:]) for x in range(a + 1, b)]
        o = {'Kelompok': r['kelompok'], 'Rantaian konsep': r['rantaian'], 'Bidang bengkel': r.get('bidang_bengkel', ''), 'Bidang AM': r['bidang']}
        for c in COLS:
            o[c] = '\n'.join(s + ' ' + K.get(s, {}).get('standard_kandungan', '') for s in cells[c])
        o['Mula baharu'] = 'Ya' if mprim == 0 and not anch else ''
        o['Jeda'] = ', '.join('T%d' % x for x in gaps)
        if dkst:
            code = r['rantaian'].split(' ')[0]
            o['M1 DK2027'] = '\n'.join(s['id_st'] + ' ' + re.sub(r'^\d+\.\d+\s*', '', s['subtajuk']) + (' (sekunder)' if s['rantaian_konsep'].split(' ')[0] != code else '')
                                       for s in dkst if s['rantaian_konsep'].split(' ')[0] == code or (s.get('rantaian_sekunder') or '').split(' ')[0] == code)
        rows.append(o)

    wb = Workbook()
    ws = wb.active; ws.title = 'Panduan'
    tarikh = datetime.date.today().strftime('%d/%m/%Y')
    teks = [
        ('Pemetaan Topikal Matematik dan Matematik Tambahan', 'tajuk'),
        ('Dijana daripada fail CSV projek pada ' + tarikh + '. Sumber kandungan: DSKP KSSM Matematik T1 hingga T5, Matematik Tambahan T4 dan T5, dan DK Matematik T1 (bermula 2027).', ''),
        ('', ''),
        ('Helaian', 'sub'),
        ('Rantaian x Tingkatan: setiap rantaian konsep dengan SK bagi M1 hingga M5, AM4, AM5, penanda Mula baharu dan Jeda, serta subtajuk DK2027 T1.', ''),
        ('Pemberatan Bidang (lensa Bengkel, 5 bidang DSKP Matematik) dan Pemberatan Bidang AM (lensa Matematik Tambahan): bilangan dan peratus SP mengikut bidang dan tingkatan; proksi [INFERENS], bukan jam atau wajaran rasmi.', ''),
        ('Klasifikasi Prasyarat: setiap SK Matematik Tambahan dikelaskan KRITIKAL, PENTING, SOKONGAN, DALAMAN AM atau TIADA PRASYARAT daripada pautan, dengan keutamaan intervensi. [INFERENS]', ''),
        ('SK: %d Standard Kandungan dengan kelompok, rantaian konsep, peranan, kemahiran, bidang projek dan bidang DSKP.' % len(kel), ''),
        ('SP KSSM: %d Standard Pembelajaran.' % len(inv), ''),
        ('Pautan: %d pautan SP Matematik ke SP Matematik Tambahan (sasaran sentiasa SP Matematik Tambahan).' % len(pau), ''),
        ('DK27 Subtajuk, DK27 SP: Dokumen Kurikulum Matematik T1 (bermula 2027).', ''),
        ('M1 lama ke DK27, DK27 dari lama: pemetaan SP M1 KSSM ke SP DK2027.', ''),
        ('Pautan warisan DK27: kesan DK2027 T1 pada pautan bersumber SP M1 (kekal, perlu semak, dilemahkan, terputus dalam T1 sahaja).', ''),
        ('', ''),
        ('Cara membaca ID', 'sub'),
        ('M1-B2-SK2.1 = Matematik T1, Bab 2, Standard Kandungan 2.1. B ialah Bab, bukan Bidang. SP menambah satu aras: M1-B2-SP2.1.1.', ''),
        ('K01b = kelompok K01, rantaian konsep b. Kod K ialah pengelompokan projek, bukan istilah DSKP.', ''),
        ('DK1-B7-ST7.3 = DK2027 T1, Bab 7, Subtajuk 7.3 (DK2027 tiada SK).', ''),
        ('', ''),
        ('Label', 'sub'),
        ('[DSKP] ada dalam dokumen kurikulum. [INFERENS] rumusan projek; perlu disahkan guru. Kelompok, rantaian konsep, nama bidang projek, penanda dan kesan DK27 ialah [INFERENS].', ''),
        ('Jenis hubungan: SAMBUNGAN, GENERALISASI, ALAT, NOTASI, TIADA PRASYARAT.', ''),
        ('Mula baharu: rantaian tanpa nod Matematik dan tanpa pautan kuat bukan-ALAT daripada Matematik. Jeda: tingkatan kosong antara dua kemunculan; kekosongan kurikulum, bukan bukti murid lupa.', ''),
        ('', ''),
        ('Hasil utama bengkel', 'sub'),
        ('1. Matriks Pemetaan DSKP: helaian Rantaian x Tingkatan. 2. Klasifikasi Topik Prasyarat: helaian Klasifikasi Prasyarat (draf [INFERENS]). 3. Analisis Pemberatan Bidang: helaian Pemberatan Bidang. 4. Kerangka Pentaksiran SBP: di luar data fail ini.', ''),
        ('', ''),
        ('Had', 'sub'),
        ('Data belum diaudit sepenuhnya. Lajur perlu_semak_visual = Y bermaksud teks belum disemak lawan imej PDF. Pautan berkeyakinan rendah perlu disahkan guru.', ''),
        ('Teks SP dan SK disalin daripada dokumen kurikulum Kementerian Pendidikan Malaysia.', ''),
    ]
    ws.column_dimensions['A'].width = 120
    for i, (s, g) in enumerate(teks, 1):
        c = ws.cell(row=i, column=1, value=s)
        c.alignment = Alignment(wrap_text=True, vertical='top')
        if g == 'tajuk': c.font = Font(bold=True, size=16, color='1D5F8F')
        elif g == 'sub': c.font = Font(bold=True, size=12)

    def isi_matriks(w, lajur):
        for row in w.iter_rows(min_row=2):
            for c in row:
                k = lajur[c.column - 1]
                if k in ('M1', 'M2', 'M3', 'M4', 'M5') and c.value: c.fill = M_FILL
                elif k in ('AM4', 'AM5') and c.value: c.fill = AM_FILL
                elif k == 'M1 DK2027' and c.value: c.fill = DK_FILL
                elif k in ('Mula baharu', 'Jeda') and c.value: c.fill = FLAG_FILL
        w.freeze_panes = 'D2'

    lb = {c: 34 for c in COLS}; lb.update({'Kelompok': 22, 'Rantaian konsep': 30, 'Bidang bengkel': 18, 'Bidang AM': 13, 'Mula baharu': 10, 'Jeda': 10, 'M1 DK2027': 34})
    _helaian(wb, 'Rantaian x Tingkatan', rows, lebar=lb, isi=isi_matriks)
    for _lensa, _nama in (('bk', 'Pemberatan Bidang'), ('am', 'Pemberatan Bidang AM')):
      bid, pc, ptot = pemberatan(inv, kel, _lensa)
      prow = []
      for b in bid:
          o = {'Bidang': b}
          for x in PB_COLS:
              n = pc.get((b, x), 0)
              o[x + ' SP'] = n
              o[x + ' %'] = round(100 * n / ptot[x], 1) if ptot[x] else 0
          prow.append(o)
      o = {'Bidang': 'Jumlah'}
      for x in PB_COLS:
          o[x + ' SP'] = ptot[x]; o[x + ' %'] = 100
      prow.append(o)

      def isi_pb(w, lajur):
          for row in w.iter_rows(min_row=2):
              for c in row:
                  if lajur[c.column - 1].endswith('%') and isinstance(c.value, (int, float)) and c.value >= 40 and row[0].value != 'Jumlah':
                      c.fill = FLAG_FILL
          n = w.max_row + 2
          w.cell(row=n, column=1, value='[INFERENS] Bilangan SP ialah proksi pemberatan, bukan jam atau wajaran rasmi. Lensa Bengkel: SP Matematik ikut bidang DSKP bab; SP AM ikut padanan (Algebra dan Kalkulus ke Perkaitan dan Algebra; Geometri dan Trigonometri ke Sukatan dan Geometri; Statistik ke Statistik dan Kebarangkalian). Lensa AM: bidang projek aras rantaian; Set, Logik dan Rangkaian dalam Statistik. AM4 termasuk bab elektif (Penyelesaian Segi Tiga, Nombor Indeks) dan AM5 termasuk bab elektif (Pengaturcaraan Linear, Kinematik). Sel kuning: 40 peratus atau lebih.')
      _helaian(wb, _nama, prow, isi=isi_pb)
    klas = rd('klasifikasi_prasyarat_AM.csv')
    if klas:
        KF = {'KRITIKAL': PatternFill('solid', fgColor='F8D7D4'), 'PENTING': FLAG_FILL, 'SOKONGAN': M_FILL, 'DALAMAN AM': AM_FILL, 'TIADA PRASYARAT': PatternFill('solid', fgColor='EEEEEE')}
        def isi_k(w, lajur):
            j = lajur.index('klasifikasi'); u = lajur.index('keutamaan')
            for row in w.iter_rows(min_row=2):
                f = KF.get(row[j].value)
                if f: row[j].fill = f
                if row[u].value == 'TINGGI': row[u].font = Font(bold=True, color='B3261E')
        _helaian(wb, 'Klasifikasi Prasyarat', klas, isi=isi_k)
    _helaian(wb, 'SK', kel)
    _helaian(wb, 'SP KSSM', inv, lebar={'standard_pembelajaran': 60, 'catatan': 60})
    _helaian(wb, 'Pautan', pau)
    if dkst:
        _helaian(wb, 'DK27 Subtajuk', dkst)
        _helaian(wb, 'DK27 SP', dksp, lebar={'standard_pembelajaran': 60, 'catatan': 60})
    if lama: _helaian(wb, 'M1 lama ke DK27', lama)
    if dari: _helaian(wb, 'DK27 dari lama', dari)
    if waris:
        def isi_w(w, lajur):
            j = lajur.index('kesan') + 1
            for row in w.iter_rows(min_row=2):
                f = KESAN_FILL.get(row[j - 1].value)
                if f: row[j - 1].fill = f
        _helaian(wb, 'Pautan warisan DK27', waris, isi=isi_w)
    wb.save(keluar)
    return keluar
