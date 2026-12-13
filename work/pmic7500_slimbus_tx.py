"""Install disconnected-bus pending TX bookkeeping at its retained stop."""
def apply(g):
 import json
 from checkpoint_codec import architectural_state
 from slimbus_pending_rx import PendingRx
 from slimbus_pending_tx import PendingRxTx
 assert g['kernel_instruction_estimate']==7357307746
 b=g['cold_bam_models']['0x28084000'];backend=b.dma_backend
 assert type(backend) is PendingRx and b.state['ctrl']==2 and b.pipes[1]['ctrl']==0x22
 before=(architectural_state(g['u']),g['instruction_clock'].now(),g['kernel_instruction_estimate'],json.dumps([b.state,b.pipes,b.fifos,backend.pending],sort_keys=True))
 backend.__class__=PendingRxTx;backend.enable_tx_posting()
 assert before==(architectural_state(g['u']),g['instruction_clock'].now(),g['kernel_instruction_estimate'],json.dumps([b.state,b.pipes,b.fifos,backend.pending],sort_keys=True))
 record={'installed_at':7357307746,'scope':'Bounded TX posting on disconnected bus; no completion, IRQ, bus delivery or RAM writes','existing_cpu_clock_count_registers_rx_queues_unchanged':True}
 g['out']['slimbus_pending_tx_install']=record
 return record
