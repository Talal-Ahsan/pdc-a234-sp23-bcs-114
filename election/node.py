from journal import append
import argparse, socket, threading, time
from datetime import datetime
from xmlrpc.server import SimpleXMLRPCServer
from xmlrpc.client import ServerProxy

parser = argparse.ArgumentParser()
parser.add_argument('--id',type=int,required=True,choices=range(5))
me = parser.parse_args().id
peers = [f'http://127.0.0.1:{9000+i}' for i in range(5)]
socket.setdefaulttimeout(0.35)
leader = None
elect = threading.Event()
elect.set()

def log(s):
    append(f'N{me}  {s}')

def receive(kind, sender):
    global leader
    log(f'RX {kind} from N{sender}')
    if kind == 'ELECTION':
        elect.set()
        log(f'TX OK to N{sender}')
    elif kind == 'COORDINATOR':
        if sender < me:
            elect.set()
        else:
            leader = sender
            elect.clear()
    return True

def send(i,kind):
    if kind!='PING': log(f'TX {kind} to N{i}')
    try:
        with ServerProxy(peers[i]) as client:
            ok = client.receive(kind,me)
        if kind=='ELECTION': log(f'RX OK from N{i}')
        return ok
    except OSError:
        log(f'{kind} failed N{i}')
        return False

def state():
    return -1 if leader is None else leader

if __name__=='__main__':
    server = SimpleXMLRPCServer(('127.0.0.1',9000+me),logRequests=False)
    server.register_function(receive)
    server.register_function(state)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    time.sleep(1)
    misses = 0
    while True:
        if elect.is_set() or leader is None:
            elect.clear()
            leader = None
            replies = [send(i,'ELECTION') for i in range(me+1,5)]
            if not any(replies) and leader is None:
                leader = me
                log('LEADER')
                for i in range(5):
                    if i!=me: send(i,'COORDINATOR')
            misses = 0
        elif leader!=me:
            old = leader
            if send(old,'PING') or old!=leader:
                misses = 0
            else:
                misses += 1
                log(f'MISS {misses} leader N{old}')
                if misses==3:
                    elect.set()
                    continue
        elect.wait(1)
