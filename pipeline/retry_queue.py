"""FIFO first-pass + delayed min-heap. No per-item retry sleeps."""
from collections import deque
import heapq,itertools,time
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from tmdb_client import RetryLater,BadResponse,BudgetExceeded

def run_queue(items,work,*,key=lambda x:str(x),clock=time.monotonic,sleep=time.sleep,tail_wait=30,label='TMDB',stats=None,workers=1):
    if workers>1:return concurrent_queue(items,work,key=key,clock=clock,sleep=sleep,tail_wait=tail_wait,label=label,stats=stats,workers=workers)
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

def concurrent_queue(items,work,*,key,clock,sleep,tail_wait,label,stats,workers):
    ready=deque(items);delayed=[];seq=itertools.count();done=[];bad=[];pending={}
    total=len(ready);last=clock();turns=0;idle=0.;requeues=0;exhausted=False
    print(f'{label}: queue started, {total} tasks, workers={workers}',flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while ready or delayed or pending:
            while ready and not exhausted and len(pending)<workers:
                item=ready.popleft();pending[pool.submit(work,item)]=item;turns+=1
            if not pending:
                if exhausted or not delayed:break
                delay=max(0,delayed[0][0]-clock())
                if idle+delay>tail_wait:break
                if delay:sleep(delay);idle+=delay
                while delayed and delayed[0][0]<=clock():ready.append(heapq.heappop(delayed)[2])
                continue
            finished,_=wait(tuple(pending),timeout=5,return_when=FIRST_COMPLETED)
            for future in finished:
                item=pending.pop(future)
                try:done.append((item,future.result()))
                except RetryLater as e:
                    heapq.heappush(delayed,(clock()+max(.05,e.delay),next(seq),item));requeues+=1
                except BadResponse as e:
                    bad.append({'id':key(item),'status':'BAD_RESPONSE','reason':e.reason})
                except BudgetExceeded:
                    ready.append(item);exhausted=True
            if clock()-last>=15 or (len(done)+len(bad)>0 and (len(done)+len(bad))%100==0):
                print(f'{label}: done={len(done)}/{total} bad={len(bad)} ready={len(ready)} active={len(pending)} retry_queue={len(delayed)} turns={turns} {stats() if stats else ""}',flush=True);last=clock()
    deferred=[{'id':key(x),'status':'DEFERRED_BUDGET_OR_COOLDOWN'} for x in ready]
    deferred.extend({'id':key(x),'status':'DEFERRED_RETRY'} for _,_,x in delayed)
    report={'total':total,'completed':len(done),'bad':bad,'deferred':deferred,'requeues':requeues}
    print(f'{label}: complete={len(done)} bad={len(bad)} deferred={len(deferred)} requeues={requeues}',flush=True)
    return done,report
