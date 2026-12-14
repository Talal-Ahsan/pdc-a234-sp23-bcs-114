import csv, json, re, time, threading
from collections import Counter, defaultdict
from pathlib import Path
from ipaddress import IPv4Address

pattern = re.compile(rb'(\S+) - - \[\d\d/\w{3}/\d{4}:\d\d:\d\d:\d\d\] "GET \S+ HTTP/1\.1" ([2-5]\d\d) (\d+)')

def parse(line):
    m = pattern.fullmatch(line.rstrip())
    if m:
        try:
            ip, status, size = m.groups()
            return str(IPv4Address(ip.decode())), int(status), int(size)
        except ValueError:
            pass

def transform(records):
    for r in records:
        if r:
            yield r[0], str(r[1]//100)+'xx', r[2]

def aggregate(records):
    ips, statuses = defaultdict(lambda:[0,0]), Counter()
    for ip, bucket, size in records:
        stats = ips[ip]
        stats[0] += 1
        stats[1] += size
        statuses[bucket] += 1
    return dict(ips), statuses

def chunk(bounds):
    start, end = bounds
    with open('log.txt','rb') as f:
        f.seek(start)
        return aggregate(transform(map(parse, f.read(end-start).splitlines())))

def run(n, mode):
    start = time.perf_counter()
    with open('log.txt','rb') as f:
        offsets = [0]
        for i,line in enumerate(f,1):
            if i % (500000//n) == 0:
                offsets.append(f.tell())
    assert i == 500000
    bounds = list(zip(offsets, offsets[1:]))
    if mode == 'threaded':
        parts = [None]*n
        def work(i):
            parts[i] = chunk(bounds[i])
        ts = [threading.Thread(target=work,args=(i,)) for i in range(n)]
        for t in ts: t.start()
        for t in ts: t.join()
    else:
        from multiprocessing import Pool
        with Pool(n) as pool:
            parts = pool.map(chunk,bounds)
    totals, counts = defaultdict(lambda:[0,0]), Counter()
    for ips, statuses in parts:
        counts.update(statuses)
        for ip,(requests,size) in ips.items():
            totals[ip][0] += requests
            totals[ip][1] += size
    save(mode,n,start,totals,counts)

def save(mode,n,start,ips,counts):
    elapsed = time.perf_counter()-start
    top = min(ips,key=lambda ip:(-ips[ip][0],ip))
    result = dict(roll='SP23-BCS-114',mode=mode,num_workers=n,elapsed_seconds=elapsed,
                  total_lines=500000,status_counts=counts,top_ip=top,top_ip_requests=ips[top][0])
    for name in ['summary','summary_'+mode]:
        Path(name+'.json').write_text(json.dumps(result,indent=2))
    data = json.dumps(ips,sort_keys=True)
    if Path('per_ip.json').exists():
        assert Path('per_ip.json').read_text()==data
    Path('per_ip.json').write_text(data)
    with open('results.csv','a',newline='') as f:
        w = csv.writer(f)
        if not f.tell(): w.writerow(['mode','workers','elapsed_seconds'])
        w.writerow([mode,n,elapsed])
    print(result,flush=True)
