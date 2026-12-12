"""Read-only ownership audit for the paused virtual board."""
def apply(g):
 ranges=g['demand_ram'].ranges;overlaps=[]
 for start,end in sorted(g['u']._checkpoint_mmio):
  for a,b in ranges:
   lo=max(a,start);hi=min(b,end)
   if lo<hi:overlaps.append({'start':hex(lo),'bytes':hi-lo})
 return {'mmio_in_advertised_ram':overlaps,'guest_execution':False}
