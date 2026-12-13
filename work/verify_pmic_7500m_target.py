"""Verify the completed checkpoint in a fresh process, then select it for recovery."""
import sys,json,hashlib,zipfile,subprocess,time,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATUS=ROOT/'outputs/verification/pmic-continuation-7500m-live.json'
RESULT=ROOT/'outputs/verification/pmic-target-7500m-restore.json'
def child(descriptor):
 sys.path[:0]=[str(ROOT/'work'),str(ROOT/'work/analysis-deps')]
 from checkpoint_codec import load_checkpoint
 from bugcheck_observer import active
 g=load_checkpoint(descriptor['path'],native=False)
 assert g['kernel_instruction_estimate']==descriptor['count']
 assert g['kernel_instruction_estimate']-g['pmic_helper_instruction_offset']>=7500000000
 assert not g.get('kernel_debug_events') and active(g) is None
 assert g.get('ssbi_virtual') and g.get('virtual_mmio_ram_exclusions')
 assert g['options'].max_native_faults==32768
 stmia=[e for e in g['translation_abort_events'] if e.get('instruction')=='a3e80210' and e.get('cross_page_store')]
 assert stmia and all(e.get('native_retry',{}).get('completed') for e in stmia)
 from slimbus_pending_tx import PendingRxTx
 slimbus=g['cold_bam_models']['0x28084000'].dma_backend
 assert isinstance(slimbus,PendingRxTx) and slimbus.record['tx_submissions']>0
 assert g['out']['slimbus_pending_tx_install']['installed_at']==7357307746
 assert g['out']['host_fault_budget_7250m']['recent_native_retries_completed']==64
 kernel=ROOT/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe'
 assert hashlib.sha256(kernel.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
 result={'passed':True,'checkpoint':descriptor,'native_instructions':g['kernel_instruction_estimate'],'continuation_instructions':g['kernel_instruction_estimate']-g['pmic_helper_instruction_offset'],'assisted_instructions_excluded':g['pmic_helper_instruction_offset'],'fresh_process':True,'guest_execution':False,'guest_bugcheck_active':False,'kernel_preserved':True,'native_fault_limit':g['options'].max_native_faults,'cross_page_stmia_native_retries':len(stmia),'slimbus_tx_submissions':slimbus.record['tx_submissions'],'free_bytes':shutil.disk_usage(ROOT).free,'scope':'Experimental virtual board; full boot and phone compatibility not established'}
 RESULT.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
def main():
 state=json.loads(STATUS.read_text());descriptor=state['checkpoint'];path=Path(descriptor['path'])
 if '--child' in sys.argv:child(descriptor);return
 if state['state']!='target-reached' or state['natural_instructions']<7500000000:raise ValueError('Target has not been reached')
 # Wait for the worker and its source-restoring parent to finish before staging.
 sys.path.insert(0,str(ROOT/'work'));from process_health import process_alive
 for _ in range(60):
  if process_alive(state['pid']) is False:break
  time.sleep(.25)
 else:raise RuntimeError('Completed worker remains active')
 if hashlib.sha256(path.read_bytes()).hexdigest()!=descriptor['sha256']:raise ValueError('Checkpoint digest mismatch')
 with zipfile.ZipFile(path) as z:manifest=json.loads(z.read('manifest.json'))
 changes=[]
 with zipfile.ZipFile(path.with_suffix('.sources.zip')) as z:
  for name,digest in manifest['dependencies'].items():
   p=Path(name).resolve();original=p.read_bytes();data=z.read(p.relative_to(ROOT).as_posix())
   if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Archived source mismatch')
   if hashlib.sha256(original).hexdigest()!=digest:changes.append((p,original,data))
 backup=ROOT/'work'/('target-verify-source-rollback-'+str(time.time_ns())+'.zip')
 with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as z:
  for p,original,_ in changes:z.writestr(p.relative_to(ROOT).as_posix(),original)
 try:
  for p,_,data in changes:p.write_bytes(data)
  r=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--child'],cwd=ROOT)
  if r.returncode:raise RuntimeError('Fresh target restore failed')
 finally:
  for p,original,_ in changes:p.write_bytes(original)
  assert all(p.read_bytes()==original for p,original,_ in changes)
 from control_files import atomic_json
 selected={**descriptor,'source_archive':str(path.with_suffix('.sources.zip')),'source_archive_sha256':hashlib.sha256(path.with_suffix('.sources.zip').read_bytes()).hexdigest(),'fresh_process_verified':True}
 atomic_json(ROOT/'outputs/checkpoints/latest.json',selected)
 old_guard=ROOT/'outputs/verification/current-storage-guard.json'
 preserved=ROOT/'outputs/verification/pre-pmic-storage-guard-20261213.json'
 if old_guard.exists() and not preserved.exists():shutil.copy2(old_guard,preserved)
 atomic_json(old_guard,{'child_pid':None,'stop_reason':'Completed 7.5B continuation; durable checkpoint verified','latest_checkpoint':selected,'free_end_bytes':shutil.disk_usage(ROOT).free,'scope':'Completed offline virtual-board experiment; no active CPU'})
 print('Verified checkpoint selected for future recovery; current sources preserved')
if __name__=='__main__':main()
