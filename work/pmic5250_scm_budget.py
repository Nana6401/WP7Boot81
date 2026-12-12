"""Extend only the host diagnostic budget; unavailable power service stays absent."""
def apply(g):
 import importlib,scm_power_control
 from checkpoint_codec import architectural_state,device_fingerprints
 from unicorn.arm_const import UC_ARM_REG_PC
 if g['u'].reg_read(UC_ARM_REG_PC)!=0x85c661dc or g['out']['stop_reason']!='Kernel probe: Bounded unsupported SCM power requests reached':raise ValueError('SCM budget boundary differs')
 record=g['out']['scm_power_service']
 if record['total']!=4096 or record.get('request_limit',4096)!=4096 or g.get('kernel_debug_events'):raise ValueError('Unexpected SCM diagnostic history')
 before=(architectural_state(g['u']),device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 importlib.reload(scm_power_control);record['request_limit']=65536
 assert before==(architectural_state(g['u']),device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 return {'old_limit':4096,'new_limit':65536,'unsupported_result':-4,'guest_execution':False}
