from pathlib import Path
p=Path('outputs/driver-port/nt-uart/l800_uart_wdm.c')
s=p.read_text().replace('for(ULONG i=0;i<list->Count;i++) {\n        PCM_PARTIAL_RESOURCE_LIST partial=&list->List[i].PartialResourceList;', 'PCM_FULL_RESOURCE_DESCRIPTOR full=&list->List[0];\n    for(ULONG i=0;i<list->Count;i++) {\n        PCM_PARTIAL_RESOURCE_LIST partial=&full->PartialResourceList;').replace('    }\n    if(!found) return STATUS_DEVICE_CONFIGURATION_ERROR;', '        full=(PCM_FULL_RESOURCE_DESCRIPTOR)&partial->PartialDescriptors[partial->Count];\n    }\n    if(!found) return STATUS_DEVICE_CONFIGURATION_ERROR;')
p.write_text(s)
p=Path('work/build_donor_import_contract.py');s=p.read_text().replace("imports=[x[6:] for x in undefined if x.startswith('__imp_')]", "imports=[x[6:] for x in undefined if x.startswith('__imp_')]+[x for x in undefined if x=='memcpy']") ;p.write_text(s)
