"""Retire only completed, owned retry observers; never a guest/IRQ/model hook.

The live probe's existing callback installer did not retain hook handles. This
small compatibility wrapper captures handles for future retry observers while
delegating every other registration unchanged. Previously installed hooks stay.
"""
from unicorn import UC_HOOK_CODE

def enable_retry_retirement(u):
 installed=getattr(u,'_owned_retry_retirement',None)
 if installed is not None:return installed
 original=u.hook_add;metrics=dict(installed=0,retired=0,active=0)
 def hook_add(htype,callback,user_data=None,begin=1,end=0,*args,**kwargs):
  owned=(htype==UC_HOOK_CODE and getattr(callback,'__qualname__','').endswith('kernel_exception.<locals>.watch_retry') and isinstance(user_data,dict) and isinstance(user_data.get('native_retry'),dict) and 'fault_pc' in user_data and 'access' in user_data)
  if not owned:return original(htype,callback,user_data,begin,end,*args,**kwargs)
  handle=[]
  def observe(uc,address,size,data):
   callback(uc,address,size,data)
   if data['native_retry'].get('completed'):
    data['native_retry']['observer_retired']=True
    uc.hook_del(handle[0]);metrics['active']-=1;metrics['retired']+=1
  handle.append(original(htype,observe,user_data,begin,end,*args,**kwargs))
  metrics['installed']+=1;metrics['active']+=1
  return handle[0]
 u.hook_add=hook_add;u._owned_retry_retirement=metrics
 return metrics
