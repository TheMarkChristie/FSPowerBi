"""Research only: validate every PBIR file in the report folder against Microsoft's published JSON schemas
(the same schemas Power BI Desktop enforces on open).  Needs internet access (reads schemas from GitHub).
Usage: python validate_report.py"""
import glob, json, os, sys, urllib.request
try:
    import jsonschema
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT7
except ImportError:
    sys.exit('needs: pip install jsonschema referencing')

HERE = os.path.dirname(os.path.abspath(__file__))
RP = os.path.join(os.path.dirname(HERE), 'FieldServiceReports.Report')
BASE_MS = 'https://developer.microsoft.com/json-schemas/'
BASE_GH = 'https://raw.githubusercontent.com/microsoft/json-schemas/main/'
cache = {}

def retrieve(uri):
    if uri not in cache:
        url = BASE_GH + uri[len(BASE_MS):] if uri.startswith(BASE_MS) else uri
        with urllib.request.urlopen(url, timeout=60) as r:
            cache[uri] = json.load(r)
    return Resource.from_contents(cache[uri], default_specification=DRAFT7)

registry = Registry(retrieve=retrieve)
files = [f for f in glob.glob(os.path.join(RP, '**', '*.json'), recursive=True) if 'StaticResources' not in f]
files.append(os.path.join(RP, 'definition.pbir'))
bad = 0
for f in sorted(files):
    doc = json.load(open(f, encoding='utf-8'))
    schema_url = doc.get('$schema')
    rel = os.path.relpath(f, RP)
    if not schema_url:
        print('NO $schema ', rel); bad += 1; continue
    schema = retrieve(schema_url).contents
    v = jsonschema.Draft7Validator(schema, registry=registry)
    errs = sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))
    if errs:
        bad += 1
        print('INVALID', rel)
        for e in errs[:6]:
            print('    ', '/'.join(str(p) for p in e.absolute_path), '->', e.message[:200])
    else:
        print('ok     ', rel)
print('\nINVALID FILES:', bad)
