import os, time
from datetime import datetime

def append(message):
    with open("election.lock","a+b") as guard:
        if os.name=="nt":
            import msvcrt
            guard.seek(0)
            while True:
                try:
                    msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
                    break
                except OSError: time.sleep(.001)
        else:
            import fcntl
            fcntl.flock(guard,fcntl.LOCK_EX)
        with open("election_log.txt","a") as out:
            print(datetime.now().isoformat(timespec="milliseconds"),message,sep="  ",file=out)
