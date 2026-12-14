"""Local Spark workers read disjoint byte ranges from a shared log."""
import os, time, json, sys, re
from pathlib import Path
from pyspark import SparkConf, SparkContext

def mapper(bounds):
    # Same GET extraction as the streaming mapper in Appendix C.
    path,lo,hi=bounds
    pattern=re.compile(rb'"GET (\S+) HTTP')
    with open(path,'rb') as f:
        f.seek(lo)
        if lo: f.readline()
        while f.tell()<=hi:
            line=f.readline()
            if not line: break
            match=pattern.search(line)
            if match: yield match[1].decode(),1

def partition(it):
    pids.add({os.getpid()})
    for bounds in it:
        yield from mapper(bounds)

class Union:
    def zero(self,value): return set()
    def addInPlace(self,a,b): return a|b

if __name__=='__main__':
    n=int(sys.argv[1])
    os.environ['PYSPARK_PYTHON']=sys.executable
    conf=(SparkConf().setMaster(f'local[{n}]').setAppName('PDC access log')
          .set('spark.ui.port','8080').set('spark.driver.host','127.0.0.1')
          .set('spark.driver.bindAddress','127.0.0.1').set('spark.ui.bindAddress','127.0.0.1')
          .set('spark.python.worker.reuse','true'))
    sc=SparkContext(conf=conf)
    try:
        pids=sc.accumulator(set(),Union())
        path=str(Path('log.txt').resolve())
        total=os.path.getsize(path)
        chunks=[(path,total*i//16,total*(i+1)//16) for i in range(16)]
        sc.setJobDescription('GET path counts across 16 input partitions')
        start=time.perf_counter()
        counts=(sc.parallelize(chunks,16).mapPartitions(partition)
                .reduceByKey(lambda a,b:a+b,numPartitions=2))
        top=counts.takeOrdered(20,key=lambda pair:(-pair[1],pair[0]))
        elapsed=time.perf_counter()-start
        assert sum(c for _,c in top)==500000 and len(pids.value)>=n
        result=dict(roll='SP23-BCS-114',workers=n,elapsed_seconds=elapsed,
                    top_path=top[0][0],top_count=top[0][1])
        print(result,top,pids.value,flush=True)
        folder=Path('mapreduce')/str(n)
        folder.mkdir(exist_ok=True)
        (folder/'mapreduce_metrics.json').write_text(json.dumps(result,indent=2))
        (folder/'top20.txt').write_text(''.join(f'{p}\t{c}\n' for p,c in top))
        (folder/'workers.txt').write_text(str(sorted(pids.value)))
    finally:
        sc.stop()
