#!/usr/bin/env python3
"""Build catalog/drugs.json from the Israel Ministry of Health drug registry.

Usage:  python3 tools/build_catalog.py            (downloads, writes catalog/drugs.json)

Only active, non-veterinary drugs with a package barcode are kept. One row per barcode:
  [barcode, name_en, name_he, active_ingredient, strength, form_index, pack]
`forms` holds [english, hebrew] dosage-form names referenced by form_index.
After running, bump VERSION in sw.js so phones pick up the new catalog.
"""
import datetime, json, os, re, time, urllib.request

API = 'https://registries.health.gov.il/api/Medicines/GetMedicines'
OUT = os.path.join(os.path.dirname(__file__), '..', 'catalog', 'drugs.json')
PAGE = 500


def fetch(page):
    body = json.dumps({'searchText': '', 'pageNumber': page, 'maxResult': PAGE, 'sortBy': 'tradeNameHeb',
                       'sortDirection': 'asc', 'includeActive': True, 'includeCanceled': False}).encode()
    req = urllib.request.Request(API, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    if d.get('statusCode') != 200:
        raise SystemExit(f'registry error on page {page}: {d.get("message")}')
    return d['returnObject']


def clean(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def main():
    meds, page = {}, 0
    while True:
        ro = fetch(page)
        for m in ro['medicinesList']:
            meds[m['medicineId']] = m
        if (page + 1) * PAGE >= ro['totalRows'] or not ro['medicinesList']:
            break
        page += 1
        time.sleep(1)

    forms, form_idx, rows, seen = [], {}, [], set()
    for m in meds.values():
        if clean(m.get('veterinaryUse')) == 'כן':  # skip veterinary products
            continue
        comps = m.get('components') or []
        ingr = ' + '.join(clean(c.get('componentDesc')) for c in comps)
        strength = ' + '.join(clean(c.get('dosage')) for c in comps)
        fkey = (clean(m.get('dosageFormE')), clean(m.get('dosageFormHeb')))
        if fkey not in form_idx:
            form_idx[fkey] = len(forms)
            forms.append(list(fkey))
        for p in m.get('packages') or []:
            code = clean(p.get('barkod'))
            if not re.fullmatch(r'\d{8,14}', code) or code in seen:
                continue
            seen.add(code)
            rows.append([code, clean(m.get('tradeName')), clean(m.get('tradeNameHeb')), ingr, strength,
                         form_idx[fkey], clean(p.get('quantity'))])

    rows.sort(key=lambda r: r[0])
    out = {'source': 'Israel Ministry of Health drug registry (registries.health.gov.il/Medicines)',
           'date': datetime.date.today().isoformat(), 'count': len(rows), 'forms': forms, 'rows': rows}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print(f'{len(meds)} active drugs, {len(rows)} barcodes -> {os.path.normpath(OUT)}')


if __name__ == '__main__':
    main()
