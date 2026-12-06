import sys, zipfile, re, xml.etree.ElementTree as ET
# minimal xlsx reader (no external libs): prints all sheets' cell values row by row
fn = sys.argv[1]
z = zipfile.ZipFile(fn)
ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
ss = []
if 'xl/sharedStrings.xml' in z.namelist():
    root = ET.fromstring(z.read('xl/sharedStrings.xml'))
    for si in root.findall('m:si', ns):
        ss.append(''.join(t.text or '' for t in si.iter('{%s}t' % ns['m'])))
wb = ET.fromstring(z.read('xl/workbook.xml'))
names = [s.get('name') for s in wb.find('m:sheets', ns)]
sheets = sorted([n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml', n)], key=lambda s: int(re.findall(r'\d+', s)[-1]))
for name, sh in zip(names, sheets):
    print('=== SHEET', name)
    root = ET.fromstring(z.read(sh))
    for row in root.iter('{%s}row' % ns['m']):
        vals = []
        for c in row.findall('m:c', ns):
            v = c.find('m:v', ns); t = c.get('t')
            if v is None:
                isv = c.find('m:is', ns)
                vals.append(''.join(x.text or '' for x in isv.iter('{%s}t' % ns['m'])) if isv is not None else '')
            elif t == 's':
                vals.append(ss[int(v.text)])
            else:
                vals.append(v.text)
        if any(vals): print(' | '.join(vals))
