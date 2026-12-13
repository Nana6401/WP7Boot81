"""Stateless native counter-UDF delivery upgrade; CPU and models unchanged."""
def apply(g):
 import importlib,checkpoint_codec,debug_notifications
 before=(checkpoint_codec.architectural_state(g['u']),checkpoint_codec.device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 module=importlib.reload(debug_notifications)
 g['handle_symbol_notification']=module.handle_symbol_notification
 assert before==(checkpoint_codec.architectural_state(g['u']),checkpoint_codec.device_fingerprints(g),g['kernel_instruction_estimate'],g['instruction_clock'].now())
 return {'upgraded':'native UND delivery for UDF #FA','cpu_and_models_unchanged':True,'scope':'Guest exception handling; no counter result supplied'}
