"""Declare only advertised ordinary RAM for the existing exact-store retry guard."""
def install(g):
 demand=g.get('demand_ram')
 if demand is None:return None
 u=g['u'];ranges=[]
 mmio=tuple(getattr(u,'_checkpoint_mmio',{}))
 # Also use the profile's declared windows when callback tracking is absent.
 mmio+=tuple((int(w['base'],16),int(w['base'],16)+w['bytes']) for w in g.get('cold_platform_record',{}).get('peripheral_windows',[]))
 for start,end in demand.ranges:
  if not 0<=start<end<=1<<32 or (start|end)&4095:raise ValueError('Invalid advertised ordinary-RAM interval')
  pieces=[(start,end)]
  for a,b in mmio:
   next_pieces=[]
   for lo,hi in pieces:
    if hi<=a or lo>=b:next_pieces.append((lo,hi))
    else:
     if lo<a:next_pieces.append((lo,a))
     if b<hi:next_pieces.append((b,hi))
   pieces=next_pieces
  ranges.extend(pieces)
 u._native_restartable_ram_ranges=tuple(ranges)
 record=dict(enabled=True,instruction='03f90d02',ram_ranges=[[hex(a),hex(b)] for a,b in ranges],excluded_mmio_windows=len(set(mmio)),scope='Exact VST1.8 ordinary-RAM prefix only; native guest abort delivery, guest PTE repair and native retry; no data, PTE, register or IRQ fabrication')
 g['out']['cross_page_store_control']=record
 return record
