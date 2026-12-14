from journal import append
import subprocess, time, sys
from datetime import datetime
from pathlib import Path
from xmlrpc.client import ServerProxy

def record(text):
    append('TEST  '+text)

def agreement(n):
    return all(ServerProxy(f'http://127.0.0.1:{9000+i}').state()==n-1 for i in range(n))

nodes = []
try:
    record('START')
    for i in range(5):
        nodes.append(subprocess.Popen([sys.executable,'election/node.py','--id',str(i)]))
    time.sleep(4)
    assert agreement(5)
    record('all 5 agree on N4')
    Path('before.txt').write_bytes(Path('election_log.txt').read_bytes())
    start = time.perf_counter()
    nodes[4].kill()
    nodes[4].wait()
    record('KILLED N4')
    while time.perf_counter()-start<10:
        if agreement(4):
            record(f'all 4 agree on N3 after {time.perf_counter()-start:.3f} s')
            break
        time.sleep(.025)
    else: raise TimeoutError()
finally:
    for p in nodes:
        if p.poll() is None: p.terminate()
        p.wait()
