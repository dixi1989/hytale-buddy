import json,os,glob
S="/home/user/srv/schema/"; IDX="/home/user/jrddp/hytale-devtools/default-data/export-data/indexes/registeredAssets/"
R='/home/user/build/Laserblaster/'
cache={}
def load(f): return cache.setdefault(f,json.load(open(S+f)))
def res(ref,cur):
    f,_,p=ref.partition('#'); f=f or cur; n=load(f)
    for k in p.strip('/').split('/'):
        if k: n=n[k.replace('~1','/').replace('~0','~')]
    return n,f
ids={}
def idx(t):
    if t not in ids:
        try: ids[t]=set(json.load(open(IDX+t+'.json'))['values'])
        except FileNotFoundError: ids[t]=None
    return ids[t]
own={os.path.splitext(os.path.basename(f))[0] for f in glob.glob(R+'Server/**/*.json',recursive=True)}
def chk(v,s,cur,path):
    """returns list of errors, best branch for anyOf"""
    if '$ref' in s: s2,c=res(s['$ref'],cur); e=chk(v,s2,c,path); return e
    for u in('anyOf','oneOf'):
        if u in s and not all(set(b)<={'required'} for b in s[u]):
            br=s[u]
            tf=s.get('hytaleSchemaTypeField')
            if tf and isinstance(v,dict):
                t=v.get(tf['property'],tf.get('defaultValue'))
                if t is None and 'Parent' in v: return []
                if t not in tf['values']: return [f'{path}: Type {t} unknown {tf["values"][:5]}']
                return chk(v,br[tf['values'].index(t)],cur,path)
            rs=[chk(v,b,cur,path) for b in br]; return min(rs,key=len)
    e=[]
    t=s.get('type'); t=[t] if isinstance(t,str) else t
    if t:
        ty={'object':dict,'array':list,'string':str,'boolean':bool,'null':type(None)}
        ok=any((x in('number','integer') and isinstance(v,(int,float)) and not isinstance(v,bool)) or (x in ty and isinstance(v,ty[x])) for x in t)
        if not ok: return [f'{path}: type {type(v).__name__} not {t}']*9
    if 'const' in s and v!=s['const']: e.append(f'{path}: {v}!={s["const"]}')
    if 'enum' in s and v not in s['enum']: e.append(f'{path}: {v} not in {s["enum"]}')
    if 'hytaleAssetRef' in s and isinstance(v,str):
        x=idx(s['hytaleAssetRef']); 
        if v not in own and x is not None and v not in x: e.append(f'{path}: unknown {s["hytaleAssetRef"]} {v}')
    if 'hytaleCommonAsset' in s and isinstance(v,str):
        c=s['hytaleCommonAsset']
        if not os.path.exists(R+'Common/'+v): e.append(f'{path}: missing file {v}')
        if c.get('requiredRoots') and not v.startswith(tuple(c['requiredRoots'])): e.append(f'{path}: root {v} {c["requiredRoots"]}')
    if isinstance(v,dict):
        pr=s.get('properties',{}); ap=s.get('additionalProperties')
        for k,x in v.items():
            if k in pr: e+=chk(x,pr[k],cur,path+'.'+k)
            elif isinstance(ap,dict): e+=chk(x,ap,cur,path+'.'+k)
            elif pr: e.append(f'{path}.{k}: unknown key')
    if isinstance(v,list) and isinstance(s.get('items'),dict):
        for i,x in enumerate(v): e+=chk(x,s['items'],cur,f'{path}[{i}]')
    return e
M=[('Server/Item/Items','Item'),('Server/Item/Interactions','Interaction'),('Server/Item/RootInteractions','RootInteraction'),('Server/Models','ModelAsset'),('Server/ProjectileConfigs','ProjectileConfig'),('Server/Audio/SoundEvents','SoundEvent')]
for d,t in M:
    for f in sorted(glob.glob(f'{R}{d}/**/*.json',recursive=True)):
        r=chk(json.load(open(f)),load(t+'.json'),t+'.json',''); print('OK ' if not r else 'ERR',os.path.basename(f),*r,sep='\n   ' if r else ' ')
