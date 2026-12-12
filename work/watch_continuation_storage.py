"""Watch free space and request a durable cooperative pause below 9 GiB."""
import time,json,shutil,argparse
from pathlib import Path
from control_files import read_json,atomic_json,atomic_text
from process_health import process_alive
parser=argparse.ArgumentParser();parser.add_argument('--target',type=int,default=3500000000);target=parser.parse_args().target
root=Path(__file__).resolve().parents[1];guard=read_json(root/'outputs/verification/current-storage-guard.json');control=Path(guard['live_control_directory']);minimum=shutil.disk_usage(root).free
while process_alive(guard['child_pid']) is True:
 free=shutil.disk_usage(root).free;minimum=min(minimum,free)
 state=read_json(control/'status.json')
 atomic_json(root/('outputs/verification/continuation-storage-'+str(target)+'.json'),dict(free_bytes=free,minimum_free_bytes=minimum,worker_pid=guard['child_pid'],count=state.get('estimated_kernel_instructions'),time=time.time()))
 if free<9*1024**3:
  atomic_text(control/'pause.request','Cooperative storage pause below 9 GiB');break
 if state.get('estimated_kernel_instructions',0)>=target and state.get('state') in ('idle','paused'):break
 time.sleep(2)
