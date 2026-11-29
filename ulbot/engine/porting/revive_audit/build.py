"""產生技能效果重審的工作清單：每個 ported 檔一份，列出原版與 Revive 版說明不同的技能。"""
import csv, json, re, collections, glob, os
ROOT = os.path.dirname(os.path.abspath(__file__)) + "/../../../.."
os.chdir(ROOT)
rows = {int(x['id']): x for x in csv.DictReader(open('reference/Unlight/app/server/data/csv/ja/Feats.csv', encoding='utf-8'))}
g = {x['id']: x for x in json.load(open('data/revive/Feats.json'))}
ov = json.load(open('ulbot/engine/generated/feat_conditions_revive.json'))
consts = {}
for line in open('ulbot/engine/generated/consts.py'):
    m = re.match(r'(FEAT_\w+) = (\d+)', line)
    if m: consts[int(m.group(2))] = m.group(1)
src = {f: open(f).read() for f in sorted(glob.glob('ulbot/engine/ported/b*.py'))}
def home(no):
    c = consts.get(no)
    if not c: return None
    hit = [f for f, s in src.items() if re.search(r'\bC\.' + c + r'\b', s)]
    return sorted(hit, key=lambda f: -len(re.findall(r'\bC\.' + c + r'\b', src[f])))
def norm(s):
    s = s.replace('X', '×').replace('x', '×').replace('*', '×').replace('麻痹', '麻痺')
    s = re.sub(r'對戰對手|對手', '敵', s)
    return re.sub(r'[\s,，。、．.｢｣「」“”"\'（）()：:;；!！~～・]|自己|自身|使|將|的', '', s)
def orig(r):
    c = r['caption_tcn'] or r['caption']
    return re.sub(r'^\[.*?\]', '', c).split('|')[0].replace('__POW__', r['pow'])
by = collections.defaultdict(list)
for i, r in rows.items():
    if i not in g: continue
    o = orig(r)
    by[int(r['feat_no'])].append({"id": i, "name": g[i]['name_tcn'], "orig_pow": int(r['pow'] or 0),
        "revive_pow": ov.get(str(i), {}).get('pow'), "orig_cond": r['condition'], "revive_cond": ov.get(str(i), {}).get('cond'),
        "orig_caption": o, "revive_caption": g[i]['caption_tcn'], "text_same": norm(o) == norm(g[i]['caption_tcn'])})
out = collections.defaultdict(list); nohome = []; n = 0
for no, fs in sorted(by.items()):
    if all(f['text_same'] for f in fs): continue
    h = home(no)
    if not h: nohome.append(no); continue
    n += 1
    out[os.path.basename(h[0])].append({"feat_no": no, "const": consts[no], "files": h, "feats": fs})
for f, items in out.items():
    json.dump(items, open(f'ulbot/engine/porting/revive_audit/{f[:-3]}.json', 'w'), ensure_ascii=False, indent=1)
    print(f, len(items), sum(len(x['feats']) for x in items), sum(1 for x in items if len(x['files']) > 1))
print('feat_nos', n, 'nohome', nohome)
