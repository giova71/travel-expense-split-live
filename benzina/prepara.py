"""Scarica i prezzi del MIMIT e li divide in riquadri da mezzo grado, leggeri da aprire dal telefono."""
import collections, json, math, pathlib, statistics, sys, urllib.request
from datetime import datetime, timedelta

BASE = 'https://www.mimit.gov.it/images/exportCSV/'

def righe(nome):
    q = urllib.request.Request(BASE + nome, headers={'User-Agent': 'Mozilla/5.0 (benzina-vicina)'})
    testo = urllib.request.urlopen(q, timeout=120).read().decode('utf-8', 'replace').splitlines()
    campi = testo[1].split('|')
    return testo[0].split()[-1], [dict(zip(campi, r.split('|'))) for r in testo[2:] if r.count('|') == len(campi) - 1]

giorno, prezzi = righe('prezzo_alle_8.csv')
_, impianti = righe('anagrafica_impianti_attivi.csv')
limite = datetime.strptime(giorno, '%Y-%m-%d') - timedelta(days=8)
per_id = collections.defaultdict(dict)
for p in prezzi:
    if p['descCarburante'] != 'Benzina': continue
    quando, euro = datetime.strptime(p['dtComu'], '%d/%m/%Y %H:%M:%S'), float(p['prezzo'])
    if quando < limite or not .5 < euro < 5: continue
    per_id[p['idImpianto']]['self' if p['isSelf'] == '1' else 'servito'] = (euro, quando.strftime('%Y-%m-%d'))

riquadri, comuni = collections.defaultdict(list), collections.defaultdict(list)
for i in impianti:
    p = per_id.get(i['idImpianto'])
    try: lat, lng = float(i['Latitudine']), float(i['Longitudine'])
    except ValueError: continue
    if not p or i['Tipo Impianto'] == 'Autostradale' or not (35 < lat < 48 and 6 < lng < 19): continue
    pulisci = lambda s: ' '.join(s.split())
    comune = f"{pulisci(i['Comune'])} ({i['Provincia']})"
    comuni[comune].append((lat, lng))
    riquadri[f'{math.floor(lat*2)}_{math.floor(lng*2)}'].append(
        [pulisci(i['Bandiera']), pulisci(i['Nome Impianto']), pulisci(i['Indirizzo']), comune,
         round(lat, 5), round(lng, 5), p.get('self'), p.get('servito')])
n = sum(map(len, riquadri.values()))
if n < 10000: sys.exit(f'Solo {n} impianti: tengo i dati di prima')
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
scrivi = lambda f, d: (out / f).write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf-8')
for k, v in riquadri.items(): scrivi(k + '.json', v)
scrivi('indice.json', {'giorno': giorno, 'riquadri': sorted(riquadri), 'comuni':
    {c: [round(statistics.median(x), 4) for x in zip(*v)] for c, v in sorted(comuni.items())}})
print(giorno, n, 'impianti', len(riquadri), 'riquadri')
