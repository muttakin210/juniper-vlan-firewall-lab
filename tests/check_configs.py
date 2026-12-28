"""Offline checks for the lab configs. Run from anywhere: python tests/check_configs.py

Checks that zones, interfaces, VLAN ids, DHCP pools and policies agree with each
other, and that index.html carries the same configs as configs/. It does not
replace `commit check` on a real vSRX.
"""
import sys,re,json,pathlib,ipaddress as ip
root=pathlib.Path(__file__).resolve().parent.parent; d=root/'configs'; bad=[]
R=lambda n:(d/n).read_text(encoding='utf-8').splitlines()
def check(name,L):
    t='\n'.join(L); err=lambda m:bad.append(f'{name}: {m}')
    for l in L:
        if not re.match(r'(set|delete) \S',l) or l!=l.strip() or not l.isascii(): err('bad line '+l)
    dup={l for l in L if L.count(l)>1}
    if dup: err(f'duplicate {dup}')
    ifs={}
    for m in re.finditer(r'^set interfaces (\S+) unit (\d+) family inet (address (\S+)|dhcp)',t,re.M): ifs[f'{m[1]}.{m[2]}']=m[4]
    for m in re.finditer(r'^set interfaces (\S+) unit (\d+) vlan-id (\d+)',t,re.M):
        if m[2]!=m[3]: err(f'unit {m[2]} != vlan {m[3]}')
        if ip.ip_interface(ifs[f'{m[1]}.{m[2]}']).network!=ip.ip_network(f'192.168.{m[3]}.0/24'): err('subnet mismatch '+m[0])
    zones={}
    for m in re.finditer(r'^set security zones security-zone (\S+) interfaces (\S+)',t,re.M): zones.setdefault(m[1],set()).add(m[2])
    zi=[i for s in zones.values() for i in s]
    if len(zi)!=len(set(zi)): err('interface in two zones')
    if name[0] in '12' and set(zi)!=set(ifs): err(f'zone ifs {set(zi)^set(ifs)}')
    for m in re.finditer(r'(?:from-zone|to-zone|from zone|to zone|zones security-zone) (\S+)',t):
        if m[1] not in zones: err('unknown zone '+m[1])
    for m in re.finditer(r'^set (?:system services dhcp-local-server group \S+|protocols ospf area \S+) interface (\S+)',t,re.M):
        if name[0] in '12' and m[1] not in ifs: err('unknown if '+m[1])
    addr=set(re.findall(r'address-book global address(?:-set)? (\S+)',t))|{'any'}
    for a in re.findall(r'match (?:source|destination)-address (\S+)',t):
        if a not in addr and '/' not in a: err('unknown address '+a)
    pol={}
    for m in re.finditer(r'^set security policies (.*?) ?policy (\S+) (match|then) (\S+)',t,re.M): pol.setdefault((m[1],m[2]),set()).add(m[4])
    for k,v in pol.items():
        if not {'source-address','destination-address','application'}<=v or not v&{'permit','deny'}: err(f'incomplete policy {k} {v}')
    for p in set(re.findall(r'address-assignment pool (\S+)',t)):
        g=lambda x:re.search(rf'pool {p} family inet .*?{x} (\S+)',t)[1]
        n=ip.ip_network(g('network')); vals=[g('low'),g('high'),g('router')]
        if any(ip.ip_address(v) not in n for v in vals): err('pool '+p)
        if not any(v and str(ip.ip_interface(v).ip)==vals[2] for v in ifs.values()): err('router not an interface '+p)
    for s in re.findall(r'zone \S+ screen (\S+)',t):
        if f'ids-option {s} ' not in t: err('screen '+s)
    print(name,len(L),'lines',len(zones),'zones',len(pol),'policies')
fw=R('1-SRX-FW.txt'); check('1-SRX-FW',fw); check('2-R1',R('2-R1-router.txt'))
# apply file 3 on top of file 1
cur=list(fw)
for l in R('3-SRX-FW-after-R1.txt'):
    if l.startswith('delete '):
        k='set '+l[7:]; n=[x for x in cur if not (x==k or x.startswith(k+' '))]
        if len(n)==len(cur): bad.append('3: delete matches nothing: '+l)
        cur=n
    else: cur.append(l)
check('1+3-SRX-FW-after-R1',[l for l in cur if not l.startswith('delete ')])
a,b=[ip.ip_interface(re.search(r'address (10\.0\.0\.\S+)','\n'.join(x))[1]) for x in (cur,R('2-R1-router.txt'))]
if a.network!=b.network or a==b: bad.append('transit link')
ex='\n'.join(R('4-EX-switch-report-only.txt')); v=dict(re.findall(r'set vlans (\S+) vlan-id (\d+)',ex))
for m in re.findall(r'vlan members ([A-Z]+)$',ex,re.M)+re.search(r'\[ (.*) \]',ex)[1].split():
    if m not in v: bad.append('ex vlan '+m)
page=(root/'index.html').read_text(encoding='utf-8')
cfg=json.JSONDecoder().raw_decode(page[page.index('const CFG=')+10:])[0]
for key,f in (('fw_all','1-SRX-FW.txt'),('r1','2-R1-router.txt'),('fw_r1','3-SRX-FW-after-R1.txt'),('ex','4-EX-switch-report-only.txt')):
    if cfg[key].splitlines()!=R(f): bad.append(f'index.html and configs/{f} differ')
if '\n'.join(cfg[k] for k in ('base','interfaces','dhcp','zones','policies','nat','screen'))!=cfg['fw_all']: bad.append('index.html: SRX-FW sections and full config differ')
print('EX vlans',v); print('PROBLEMS:',*bad,sep='\n  ') if bad else print('all config checks passed'); sys.exit(bool(bad))
