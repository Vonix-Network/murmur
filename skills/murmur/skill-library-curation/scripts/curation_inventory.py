#!/usr/bin/env python3
"""Read-only skill metadata/packet inspection. Never mutates a live profile.
Only --self-test creates and renames files, inside its task-owned temporary home.
Raw CLI diagnostics, config values and skill bodies are never printed or retained.
"""
import argparse,contextlib,hashlib,io,json,os,re,shutil,subprocess,sys,tempfile
from collections import defaultdict
from pathlib import Path
sys.dont_write_bytecode=True
H=lambda raw:hashlib.sha256(raw).hexdigest()
CANON=lambda obj:json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def verify_pin(path):
 pin=json.loads(path.read_text());body=dict(pin);recorded=body.pop('pin_digest')
 assert H(CANON(body))==recorded,'PIN_DIGEST_MISMATCH'
 root=Path(pin['candidate_root']).resolve();assert root.is_dir() and pin['candidate_id']
 rows=pin['files'];assert len({r['path'] for r in rows})==len(rows)
 actual=[]
 for p in root.rglob('*'):
  assert not p.is_symlink(),'SYMLINK_NOT_ALLOWED'
  if p.is_file():actual.append(str(p.relative_to(root)))
 assert sorted(actual)==sorted(r['path'] for r in rows),'EXACT_FILE_SET_MISMATCH'
 for row in rows:
  p=(root/row['path']).resolve();assert p.is_relative_to(root)
  assert H(p.read_bytes())==row['sha256'],'FILE_DIGEST_MISMATCH'
 return {'candidate_id':pin['candidate_id'],'pin_digest':recorded,'files':len(rows),'status':'PASS','scope':'Candidate identity only; no acceptance or installation authority'}
def summarize(records,known):
 names=defaultdict(list);aliases=defaultdict(set);prefixes=defaultdict(list)
 mismatches=[];invalid=[]
 for r in records:
  if r['name']:
   names[r['name']].append(r['path'])
   for alias in [r['name'],r['directory']]:aliases[alias].add(r['path'])
  if r['name']!=r['directory']:mismatches.append(r['path'])
  if r['description_prefix']:prefixes[r['description_prefix']].append(r['path'])
  for source,values in r['toolset_declarations'].items():
   for value in values:
    if known and value not in known:invalid.append({'path':r['path'],'declaration':source,'value':value,'meaning':'Not a name in the observed toolset catalog; actual loader effect still requires a probe'})
 return {'duplicate_declared_names':{k:v for k,v in names.items() if len(v)>1},'alias_collision_leads':{k:sorted(v) for k,v in aliases.items() if len(v)>1},'directory_name_mismatches':mismatches,'shared_description_prefix_leads':[v for v in prefixes.values() if len(v)>1],'invalid_declared_toolset_names':invalid}
def records_for(root,parse):
 records=[]
 for p in sorted(root.rglob('SKILL.md')):
  if p.is_symlink() or any(x.startswith('.') for x in p.relative_to(root).parts):continue
  text=p.read_text();meta,_=parse(text);meta=meta if isinstance(meta,dict) else {}
  hm=meta.get('metadata',{});hm=hm.get('hermes',{}) if isinstance(hm,dict) else {};hm=hm if isinstance(hm,dict) else {}
  def seq(value):return [v for v in value if isinstance(v,str)] if isinstance(value,list) else []
  declarations={'top_level':seq(meta.get('requires_toolsets')),'metadata.hermes':seq(hm.get('requires_toolsets'))}
  desc=meta.get('description','');name=meta.get('name')
  records.append({'path':str(p.relative_to(root)),'name':name if isinstance(name,str) else None,'directory':p.parent.name,'description_prefix':desc[:57] if isinstance(desc,str) else None,'bytes':len(p.read_bytes()),'toolset_declarations':declarations,'declared_gates':{k:meta[k] for k in ['platforms','session_platforms','requires_toolsets','requires_tools'] if k in meta},'nested_declared_gates':{k:hm[k] for k in ['platforms','session_platforms','requires_toolsets','requires_tools'] if k in hm},'interpretation':'Declarations and discovery leads, not runtime eligibility or edit authority'})
 return records
def capture(argv,env):
 p=subprocess.run(argv,capture_output=True,text=True,env=env,timeout=90)
 assert p.returncode==0,'CLI_INSPECTION_FAILED'
 return p.stdout
def self_test(parse):
 checks=[]
 def check(name,value):
  checks.append({'id':name,'pass':bool(value)})
  assert value,name
 scratch=Path(os.environ.get('TMPDIR',''));assert scratch.is_dir() and str(scratch) not in ['.','/tmp'],'EXPLICIT_SCRATCH_REQUIRED'
 from hermes_constants import set_hermes_home_override,reset_hermes_home_override
 from tools import skills_tool as st
 with tempfile.TemporaryDirectory(prefix='curation-selftest-',dir=scratch) as temp:
  home=Path(temp);skills=home/'skills';skills.mkdir();oldcwd=Path.cwd();os.chdir(home)
  def make(folder,name,description='Synthetic curation fixture.'):
   p=skills/folder/'SKILL.md';p.parent.mkdir(parents=True);p.write_text('---\nname: '+name+'\ndescription: '+description+'\n---\nFIXTURE_'+name+'\n');return p
  a=make('diag-a','diag-b');b=make('diag-b','diag-a');known={'file','terminal'}
  rows=records_for(skills,parse);diag=summarize(rows,known)
  check('nonempty_alias_fixture',len(rows)==2)
  check('mismatch_detection',len(diag['directory_name_mismatches'])==2)
  check('alias_collision_detection',len(diag['alias_collision_leads'])==2)
  before={p.parent.name:p.read_bytes() for p in [a,b]}
  token=set_hermes_home_override(home)
  try:
   with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
    st.clear_skills_cache()
    # Do not assume every current runtime treats a mismatch as unloadable.
    before_view=json.loads(st.skill_view('diag-a',preprocess=False))
    (skills/'diag-a').rename(skills/'swap-staging');(skills/'diag-b').rename(skills/'diag-a');(skills/'swap-staging').rename(skills/'diag-b')
    st.clear_skills_cache();after_view=json.loads(st.skill_view('diag-a',preprocess=False))
   check('synthetic_directory_swap_preserves_bytes',(skills/'diag-a/SKILL.md').read_bytes()==before['diag-b'] and (skills/'diag-b/SKILL.md').read_bytes()==before['diag-a'])
   check('synthetic_swap_resolves_declared_identity',after_view.get('success') is True and after_view.get('name')=='diag-a' and 'FIXTURE_diag-a' in after_view.get('content',''))
   check('mismatch_after_swap_empty',not summarize(records_for(skills,parse),known)['directory_name_mismatches'])
  finally:reset_hermes_home_override(token);os.chdir(oldcwd)
  make('duplicate','diag-a');check('duplicate_name_detection',len(summarize(records_for(skills,parse),known)['duplicate_declared_names']['diag-a'])==2)
  folded=parse('---\nname: folded\ndescription: >-\n  folded description\n---\nBody')[0];check('installed_parser_folded_yaml',folded['description']=='folded description')
  gate={'path':'fixture','name':'fixture','directory':'fixture','description_prefix':'fixture','toolset_declarations':{'top_level':['files','file']}}
  bad=summarize([gate],known)['invalid_declared_toolset_names'];check('invalid_gate_not_valid_file',len(bad)==1 and bad[0]['value']=='files')
  root=home/'packet';root.mkdir();(root/'item.txt').write_text('nonempty fixture\n')
  pin={'candidate_id':'selftest','candidate_root':str(root),'files':[{'path':'item.txt','sha256':H((root/'item.txt').read_bytes())}]};pin['pin_digest']=H(CANON(pin));pp=home/'pin.json';pp.write_text(json.dumps(pin))
  check('positive_packet_identity',verify_pin(pp)['files']==1)
  (root/'unlisted.txt').write_text('extra')
  try:verify_pin(pp);negative=False
  except AssertionError:negative=True
  check('negative_unlisted_file_rejected',negative);(root/'unlisted.txt').unlink()
  (root/'item.txt').write_text('modified')
  try:verify_pin(pp);negative=False
  except AssertionError:negative=True
  check('negative_content_drift_rejected',negative)
  pin['pin_digest']='0'*64;pp.write_text(json.dumps(pin))
  try:verify_pin(pp);negative=False
  except AssertionError:negative=True
  check('negative_pin_digest_rejected',negative)
 return {'status':'PASS','checks':checks,'passed':len(checks),'failed':0,'temporary_fixture':'REMOVED','native_loader_before_swap_success':before_view.get('success'),'live_writes':'NONE'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,required=True);p.add_argument('--self-test',action='store_true');p.add_argument('--verify-pin',type=Path);p.add_argument('--home',type=Path);p.add_argument('--platform');p.add_argument('--out',type=Path)
 args=p.parse_args();src=args.source_root.resolve();assert (src/'agent/skill_utils.py').is_file(),'VERIFIED_HERMES_SOURCE_REQUIRED';sys.path.insert(0,str(src))
 from agent.skill_utils import parse_frontmatter
 if args.self_test:result=self_test(parse_frontmatter)
 elif args.verify_pin:result=verify_pin(args.verify_pin)
 else:
  assert args.home and args.platform and args.out,'HOME_PLATFORM_OUTPUT_REQUIRED'
  home=args.home.resolve();skills=home/'skills';assert skills.is_dir() and not args.out.exists() and not args.out.resolve().is_relative_to(home/'skills'),'NEW_OUTSIDE_SKILL_TREE_REPORT_REQUIRED'
  env=dict(os.environ);env['HERMES_HOME']=str(home)
  tools=capture(['hermes','tools','list'],env);known=set(re.findall(r'[✓✗]\s+(?:enabled|disabled)\s+(\S+)',tools));assert known,'TOOLSET_CATALOG_UNTRACED'
  raw=json.loads(capture(['hermes','prompt-size','--platform',args.platform,'--json'],env));usage=json.loads(capture(['hermes','curator','usage','--json'],env))
  rows=records_for(skills,parse_frontmatter);on_disk={str((skills/r['path']).resolve()) for r in rows};index=raw.get('skills_breakdown');assert isinstance(index,list)
  mapped={str(Path(x['path']).resolve()) for x in index if isinstance(x.get('path'),str) and x['path']};unresolved=[x.get('name') for x in index if not x.get('path')]
  entries=usage if isinstance(usage,list) else next((usage[k] for k in ['skills','entries','items'] if isinstance(usage.get(k),list)),[])
  safe_enums={'agent','user','bundled','builtin','hub','external','unknown','active','disabled','archived','dormant','imported','enabled'}
  provenance=[]
  for x in entries:
   if not isinstance(x,dict):continue
   record={'name':x['name'] if isinstance(x.get('name'),str) and re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}',x['name']) else 'INVALID_NAME_REDACTED'}
   for k in ['created_by','provenance','state']:
    if k in x:record[k]=x[k] if isinstance(x[k],str) and x[k] in safe_enums else 'UNCLASSIFIED_METADATA'
   if isinstance(x.get('pinned'),bool):record['pinned']=x['pinned']
   provenance.append(record)
  metrics={k:raw[k] for k in ['system_prompt','skills_index','memory','user_profile','tools']};assert all(isinstance(x,dict) and all(isinstance(v,int) for v in x.values()) for x in metrics.values())
  diagnostics=summarize(rows,known)
  for row in rows:row.pop('description_prefix',None)
  result={'status':'INSPECTION_COMPLETE_NOT_ACCEPTANCE','home':str(home),'platform':args.platform,'skills':rows,'diagnostics':diagnostics,'observed_toolset_names':sorted(known),'provenance':provenance,'prompt_numeric':metrics,'filesystem_only_paths':sorted(on_disk-mapped),'index_only_paths':sorted(mapped-on_disk),'unresolved_index_names':unresolved,'interpretation':'Path discrepancies require gate/source/platform classification; none implies automatic rename/deletion or hidden capability. requires_tools names are not toolset names. Config/prompt contents are discarded.','live_guidance_writes':'NONE'}
  args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');args.out.chmod(0o600)
  result={'status':result['status'],'report':str(args.out),'skills':len(rows),'duplicate_name_groups':len(result['diagnostics']['duplicate_declared_names']),'alias_collision_leads':len(result['diagnostics']['alias_collision_leads']),'invalid_declared_toolsets':len(result['diagnostics']['invalid_declared_toolset_names']),'unresolved_index_names':len(unresolved),'live_guidance_writes':'NONE'}
 print(json.dumps(result,indent=2))
if __name__=='__main__':
 try:main()
 except Exception as exc:
  print(json.dumps({'status':'BLOCKED','error_class':type(exc).__name__,'raw_diagnostics_retained':False}));raise SystemExit(1)
