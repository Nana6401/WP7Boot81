from pathlib import Path
import subprocess,json,time,sys
root=Path(__file__).resolve().parents[1]
scripts=['test_pe32_mapper.py','test_arm_mapper.py','audit_memory_allocator.py','test_arm_memory.py',
         'test_diag_capture.py','test_dload_capture.py','validate_ce_handoff.py',
         'reconstruct_osbl_ram_table.py','build_phone_map_model.py','verify_image_provenance.py']
results=[]
for script in scripts:
    process=subprocess.run([sys.executable,str(root/'work'/script)],cwd=root,text=True,capture_output=True)
    (root/'outputs/verification'/f'{Path(script).stem}.log').write_text(process.stdout+process.stderr)
    results.append(dict(test=script,passed=process.returncode==0,returncode=process.returncode))
    print(script,':','PASS' if process.returncode==0 else 'FAIL',flush=True)
process=subprocess.run([sys.executable,str(root/'work/probe_efi_entry.py'),'--phone-derived-map'],cwd=root,text=True,capture_output=True)
(root/'outputs/verification/efi-probe.log').write_text(process.stdout+process.stderr)
probe=json.loads((root/'outputs/bootloader/analysis/efi-entry-map-probe.json').read_text())
valid=(process.returncode==0 and not probe['faults'] and probe['stop_reason']=='unimplemented firmware service request'
       and probe['requests'][-1]['service']=='BootServices.OpenProtocol'
       and any(r['service']=='BootServices.GetMemoryMap' and r.get('status')=='0x0' for r in probe['requests'])
       and not probe['kernel_reached'] and not probe['hardware_allocation_validated'])
results.append(dict(test='real donor EFI probe with explicit expected boundary',passed=valid))
print('EFI probe boundary:', 'PASS' if valid else 'FAIL',flush=True)
report=dict(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),passed=all(r['passed'] for r in results),tests=results)
(root/'outputs/verification/suite.json').write_text(json.dumps(report,indent=2))
if not report['passed']:raise SystemExit(1)
