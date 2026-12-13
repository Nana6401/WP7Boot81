"""Reload narrow cross-page STMIA abort delivery without guest-state changes."""
def apply(g):
 import importlib,checkpoint_codec,arm_fault_diagnostics,arm_data_abort
 assert g['kernel_instruction_estimate']==7335101701
 before=(checkpoint_codec.architectural_state(g['u']),checkpoint_codec.device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 diagnostics=importlib.reload(arm_fault_diagnostics)
 aborts=importlib.reload(arm_data_abort)
 g['diagnose_access']=diagnostics.diagnose_access;g['describe_mapping']=diagnostics.describe_mapping
 g['enter_translation_abort']=aborts.enter_translation_abort
 assert before==(checkpoint_codec.architectural_state(g['u']),checkpoint_codec.device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 return {'upgraded':'Exact cross-page STMIA.W r3!, {r1,r12} native abort delivery','cpu_and_models_unchanged':True,'scope':'Guest repairs second-page translation or permission fault and retries; no RAM/PTE writes by adapter'}
