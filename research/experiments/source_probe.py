"""Read-only source reconnaissance. Never prints game records or saves bodies."""
import collections
import datetime
import hashlib
import json
import re
import urllib.error
import urllib.request

LIMIT = 48 * 1024 * 1024
ROOT = 'https://ddragon.leagueoflegends.com'


def summarize(obj):
    if isinstance(obj, list):
        return {'root': 'list', 'count': len(obj)}
    if not isinstance(obj, dict):
        return {'root': type(obj).__name__}
    out = {'root': 'object', 'keys': sorted(obj)[:30]}
    if isinstance(obj.get('version'), str):
        out['payload_version'] = obj['version'][:100]
    data = obj.get('data')
    if isinstance(data, dict):
        records = [x for x in data.values() if isinstance(x, dict)]
        out['records'] = len(data)
        out['data_sha256'] = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
        out['field_counts'] = dict(collections.Counter(k for x in records for k in x).most_common(30))
        out['set19_id_count'] = sum(bool(re.match(r'(?i)(DA_19_|TFT19_)', str(x.get('id', k)))) for k, x in data.items() if isinstance(x, dict))
    sets = obj.get('setData')
    if isinstance(sets, list):
        out['set_count'] = len(sets)
        out['set_number_counts'] = dict(collections.Counter(str(x.get('number')) for x in sets if isinstance(x, dict)))
        out['set19_modes'] = [{'number': x.get('number'), 'mutator': str(x.get('mutator', ''))[:80], 'champions': len(x.get('champions') or [])} for x in sets if isinstance(x, dict) and (str(x.get('number')) == '19' or re.search(r'(?:TFTSet|Set)19(?:\D|$)', str(x.get('mutator', '')), re.I))]
    return out


def probe(url):
    r = {'url': url, 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    obj = None
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'TFT-Theorycraft-Research/0.1 (metadata-only)', 'Accept': 'application/json, text/html'})
        with urllib.request.urlopen(req, timeout=15) as resp:
            r.update(status=resp.status, content_type=resp.headers.get('Content-Type'), final_url=resp.geturl())
            body = resp.read(LIMIT + 1)
        if len(body) > LIMIT:
            r['error'] = 'body_limit_exceeded'
        else:
            r.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
            try:
                obj = json.loads(body)
                r['schema'] = summarize(obj)
            except (ValueError, UnicodeError):
                r['html_next_data_present'] = b'__NEXT_DATA__' in body
    except urllib.error.HTTPError as exc:
        r['status'] = exc.code
        r['error'] = 'HTTPError'
    except (OSError, urllib.error.URLError) as exc:
        r['error'] = type(exc).__name__
        r['reason'] = str(getattr(exc, 'reason', exc))[:200]
    print(json.dumps(r, ensure_ascii=True, sort_keys=True), flush=True)
    return obj


def compare_records(older, newer):
    if not isinstance(older, dict) or not isinstance(newer, dict):
        return None
    a, b = older.get('data'), newer.get('data')
    if not isinstance(a, dict) or not isinstance(b, dict):
        return None
    shared = a.keys() & b.keys()
    changed = sum(a[k] != b[k] for k in shared)
    return {'added': len(b.keys() - a.keys()), 'removed': len(a.keys() - b.keys()), 'changed': changed, 'unchanged': len(shared) - changed}


def main():
    versions = probe(ROOT + '/api/versions.json')
    # Historical references are candidates, not assertions of current patch mapping.
    selected = ['16.23.1', '16.24.1']
    if isinstance(versions, list) and versions and isinstance(versions[0], str) and re.fullmatch(r'\d+\.\d+\.\d+', versions[0]):
        selected.insert(0, versions[0])
        print(json.dumps({'cdn_latest': versions[0]}), flush=True)
    snapshots = {}
    for ver in dict.fromkeys(selected):
        for lang, name in [('en_US', n) for n in ('tft-champion', 'tft-trait', 'tft-item', 'tft-augments')] + [('ko_KR', 'tft-champion')]:
            snapshots[ver, lang, name] = probe(f'{ROOT}/cdn/{ver}/data/{lang}/{name}.json')
    for ver, lang, name in snapshots:
        if ver == '16.23.1':
            diff = compare_records(snapshots[ver, lang, name], snapshots.get(('16.24.1', lang, name)))
            print(json.dumps({'compare_cdn': ['16.23.1', '16.24.1'], 'lang': lang, 'file': name, 'record_diff': diff}), flush=True)
    probe('https://raw.communitydragon.org/16.24/cdragon/tft/en_us.json')
    probe('https://lolchess.gg/champions/set19/ahri?hl=en-US')
    # Undocumented third-party endpoints are not automatically queried.


if __name__ == '__main__':
    main()
