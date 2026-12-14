from common import parse,transform,aggregate,save
from multiprocessing import Process,Queue
from itertools import islice
import time

def reader(out):
    with open('log.txt','rb') as f:
        while batch := list(islice(f,4096)):
            out.put(list(map(parse,batch)))
    out.put(None)

def filter_stage(src,out):
    for batch in iter(src.get,None):
        out.put(list(transform(batch)))
    out.put(None)

def reduce_stage(src,out):
    out.put(aggregate(r for batch in iter(src.get,None) for r in batch))

if __name__ == '__main__':
    start = time.perf_counter()
    a,b,c = Queue(4),Queue(4),Queue(1)
    jobs = [Process(target=reader,args=(a,)),Process(target=filter_stage,args=(a,b)),
            Process(target=reduce_stage,args=(b,c))]
    for p in jobs: p.start()
    result = c.get()
    for p in jobs: p.join()
    save('pipeline',3,start,*result)
