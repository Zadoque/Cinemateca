"""FIFO first-pass + delayed min-heap. No per-item retry sleeps."""
from collections import deque
import heapq,itertools,time
from tmdb_client import RetryLater,BadResponse,BudgetExceeded

def run_queue(items,work,*,key=lambda x:str(x),clock=time.monotonic,sleep=time.sleep,tail_wait=30,label='TMDB',stats=None):
    ready=deque(items);delayed=[];seq=itertools.count();done=[];bad=[];deferred=[]
    total=len(ready);last=clock();turns=0;idle=0.;requeues=0
    print(f'{label}: queue started, {total} tasks',flush=True)
    while ready or delayed:
        if not ready:
            when,_,_=delayed[0]
            wait=max(0,when-clock())
            if idle+wait>tail_wait:break
            if wait:sleep(wait);idle+=wait
            while delayed and delayed[0][0]<=clock():ready.append(heapq.heappop(delayed)[2])
        if not ready:continue
        item=ready.popleft();turns+=1
        try:done.append((item,work(item)))
        except RetryLater as e:
            heapq.heappush(delayed,(clock()+max(.05,e.delay),next(seq),item));requeues+=1
        except BadResponse as e:
            bad.append({'id':key(item),'status':'BAD_RESPONSE','reason':e.reason})
        except BudgetExceeded:
            ready.appendleft(item);break
        if turns%25==0 or clock()-last>=15:
            print(f'{label}: done={len(done)}/{total} bad={len(bad)} ready={len(ready)} retry_queue={len(delayed)} turns={turns} {stats() if stats else ""}',flush=True);last=clock()
    deferred=[{'id':key(x),'status':'DEFERRED_BUDGET_OR_COOLDOWN'} for x in ready]
    deferred.extend({'id':key(x),'status':'DEFERRED_RETRY'} for _,_,x in delayed)
    report={'total':total,'completed':len(done),'bad':bad,'deferred':deferred,'requeues':requeues}
    print(f'{label}: complete={len(done)} bad={len(bad)} deferred={len(deferred)} requeues={requeues}',flush=True)
    return done,report
