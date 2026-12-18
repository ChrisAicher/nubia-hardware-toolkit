"""Reproduce the ZBoard DEX inventory and direct invoke-site comparison.

Adapted from the recovered first-party scan_dex.py (2026-12-14).
No vendor code is written to disk; output contains identifiers, counts and hashes only.
Standard DEX only; no reflection/native/dynamic execution analysis.
"""
import argparse, csv, hashlib, json, struct, zipfile
from collections import Counter
from pathlib import Path
U=lambda b,o:struct.unpack_from('<I',b,o)[0]
H=lambda b,o:struct.unpack_from('<H',b,o)[0]
def leb(b,o):
 v=0;s=0
 while True:
  x=b[o];o+=1;v|=(x&127)<<s;s+=7
  if x<128:return v,o
class Dex:
 def __init__(self,b,name):
  if b[:4] != b"dex\n" or len(b) < 112: raise ValueError(f"Unsupported DEX: {name}")
  self.b=b;self.name=name
  self.s=[]
  for i in range(U(b,56)):
   p=U(b,U(b,60)+4*i);_,p=leb(b,p); self.s.append(b[p:b.index(0,p)].decode('utf8','replace'))
  self.t=[self.s[U(b,U(b,68)+4*i)] for i in range(U(b,64))]
  self.m=[]
  for i in range(U(b,88)):
   c,p,n=struct.unpack_from('<HHI',b,U(b,92)+8*i);self.m.append((self.t[c],self.s[n],p))
  self.cls={}
  for i in range(U(b,96)):
   o=U(b,100)+32*i;self.cls[self.t[U(b,o)]]=U(b,o+24)
 def methods(self):
  b=self.b
  for c,o in self.cls.items():
   if not o:continue
   counts=[]
   for _ in range(4):v,o=leb(b,o);counts.append(v)
   for _ in range(sum(counts[:2])):
    _,o=leb(b,o);_,o=leb(b,o)
   for count in counts[2:]:
    idx=0
    for _ in range(count):
     d,o=leb(b,o);idx+=d;_,o=leb(b,o);code,o=leb(b,o)
     if code:yield self.m[idx],code
 def ins(self,o):
  b=self.b;n=U(b,o+12);a=struct.unpack_from('<'+'H'*n,b,o+16);i=0
  while i<n:
   w=a[i];op=w&255
   if op==0 and w:
    if w==0x100:k=4+2*a[i+1]
    elif w==0x200:k=2+4*a[i+1]
    elif w==0x300:k=4+(a[i+1]*(a[i+2]+(a[i+3]<<16))+1)//2
    else: raise ValueError((op,w))
   elif op in (0x03,0x06,0x09,0x14,0x17,0x1b,0x24,0x25,0x26,0x2a,0x2b,0x2c) or 0x6e<=op<=0x72 or 0x74<=op<=0x78 or op in (0xfc,0xfd):k=3
   elif op in (0xfa,0xfb):k=4
   elif op==0x18:k=5
   elif op in (0x02,0x05,0x08,0x13,0x15,0x16,0x19,0x1a,0x1c,0x1f,0x20,0x22,0x23,0x29,0xfe,0xff) or 0x2d<=op<=0x3d or 0x44<=op<=0x6d or 0x90<=op<=0xaf or 0xd0<=op<=0xe2:k=2
   else:k=1
   yield i,op,a[i:i+k];i+=k
 def hits(self):
  for m,o in self.methods():
   for i,op,a in self.ins(o):
    if 0x6e<=op<=0x72 or 0x74<=op<=0x78:
     t=self.m[a[1]]
     if t[0].startswith('Landroid/hardware/Sensor') or t[0].startswith('Ldalvik/system/') and 'ClassLoader' in t[0]:yield m,i,t
PREFIXES = ['com/facebook/ads', 'com/facebook', 'com/anythink', 'com/topon', 'com/google/android/gms/ads', 'com/google/android/libraries/ads', 'ads_mobile_sdk', 'com/google/android/gms/internal/ads', 'com/google/ads/mediation', 'com/vungle', 'com/tramini', 'com/google/firebase', 'com/squareup/picasso', 'com/bytedance', 'com/ss/android', 'com/zte', 'com/zte/mifavor/miboard', 'cn/nubia', 'com/applovin', 'com/mbridge', 'com/appnext', 'com/adjust', 'com/appsflyer', 'com/ironsource', 'com/baidu', 'com/qq', 'com/tencent', 'com/kuaishou', 'com/umeng', 'com/huawei', 'com/iab/omid', 'com/google/android/gms/measurement', 'com/inmobi', 'com/pgl', 'com/huanju']

def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def analyse(path):
    with zipfile.ZipFile(path) as z:
        ds = [Dex(z.read(n), n) for n in z.namelist() if n.endswith('.dex')]
        counts = {p: sum(c.startswith('L' + p + '/') for d in ds for c in d.cls)
                  for p in PREFIXES}
        sites = [
            [d.name, m[0], m[1], hex(i), t[0], t[1]]
            for d in ds for m, i, t in d.hits()
            if t[0] == 'Landroid/hardware/SensorManager;' or 'ClassLoader' in t[0]
        ]
        special = {}
        for name in ('assets/audience_network.dex', 'res/vd.json'):
            if name in z.namelist():
                data = z.read(name)
                special[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        sdk_versions = {}
        for name in ('firebase-analytics.properties', 'play-services-ads-api.properties',
                     'play-services-ads-identifier.properties', 'play-services-ads.properties',
                     'user-messaging-platform.properties', 'ads-mobile-sdk.properties'):
            if name in z.namelist():
                for line in z.read(name).decode().splitlines():
                    if line.startswith('version='):
                        sdk_versions[name] = line.split('=', 1)[1]
        direct = Counter(t[-1] for t in sites if t[-2] == 'Landroid/hardware/SensorManager;')
        return dict(sha256=digest(path), bytes=path.stat().st_size,
                    dex_entries={d.name: len(d.cls) for d in ds},
                    defined_classes=sum(len(d.cls) for d in ds), namespaces=counts,
                    sensor_manager_invokes=dict(direct), selected_entries=special,
                    sdk_versions=sdk_versions), sites


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path)
    parser.add_argument('new', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    reports = {}
    for version, path in [('207', args.old), ('212', args.new)]:
        reports[version], sites = analyse(path)
        with (args.out / f'v{version}_sensor_calls.tsv').open('w', newline='') as f:
            writer = csv.writer(f, delimiter='\t', lineterminator='\n')
            writer.writerow(('DEX', 'class', 'method', 'code-unit-offset', 'target_class', 'target_method'))
            writer.writerows(sites)
    (args.out / 'apk_analysis.json').write_text(json.dumps(reports, indent=2) + '\n')
    with (args.out / 'sdk_namespace_counts.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('namespace_prefix', 'v207_defined_classes', 'v212_defined_classes'))
        writer.writerows((p, reports['207']['namespaces'][p], reports['212']['namespaces'][p])
                         for p in PREFIXES)


if __name__ == '__main__':
    main()
