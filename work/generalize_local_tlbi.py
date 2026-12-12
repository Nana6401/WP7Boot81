from pathlib import Path
p=Path('work/probe_efi_entry.py');s=p.read_text();start=s.index('    if options.experiment_local_tlbi:\n',s.index('image_base=int(kernel_entry'));end=s.index('    if options.experiment_skip_cpu_gates:',start)
s=s[:start]+'''    if options.experiment_local_tlbi:
        from local_tlbi_adapter import scan_sites,install_sites
        install_sites(u,image_base,scan_sites(kernel_pe),debug_read,local_tlbi_experiment,'ntoskrnl.exe')
        hal_source=pefile.PE(str(root/'outputs/extracted/lumia520-mainos/Windows/System32/HAL.DLL'))
        hal_import=next(i for d in kernel_pe.DIRECTORY_ENTRY_IMPORT if d.dll.lower()==b'hal.dll' for i in d.imports if i.name==b'HalInitSystem')
        hal_iat=image_base+hal_import.address-kernel_pe.OPTIONAL_HEADER.ImageBase
        mapped_hal=(struct.unpack('<I',debug_read(u,hal_iat,4))[0]&~1)-hal_source.OPTIONAL_HEADER.AddressOfEntryPoint+hal_source.OPTIONAL_HEADER.AddressOfEntryPoint
        # Derive from the named exported function, not the image entry point.
        hal_init=next(e.address for e in hal_source.DIRECTORY_ENTRY_EXPORT.symbols if e.name==b'HalInitSystem')
        mapped_hal=(struct.unpack('<I',debug_read(u,hal_iat,4))[0]&~1)-(hal_init&~1)
        install_sites(u,mapped_hal,scan_sites(hal_source),debug_read,local_tlbi_experiment,'HAL.DLL')
'''+s[end:]
s=s.replace("Offline single-vCPU experiment: replace two verified broadcast TLB operations with local operations in guest RAM", "Offline single-vCPU experiment: execute verified broadcast TLBI sites through corresponding local CP15 operations")
s=s.replace("    except UcError as error:out['stop_reason']='Kernel probe: '+str(error)", "    except (UcError,RuntimeError) as error:out['stop_reason']='Kernel probe: '+str(error)",1)
p.write_text(s)
