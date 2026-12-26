"""Future AGI native candidate selection, with live sandbox evaluation callbacks."""
import asyncio, json
from fi.alk.optimize import AgentOptimizer, AgentCandidate, CandidateEvaluation, OptimizationTarget
from pathlib import Path
from engine import write
from tracing import traced,FiSpanKindValues
@traced("mend.native_optimizer",FiSpanKindValues.CHAIN)
async def select(folder, ranked, all_configs, baseline, execute, emit, family):
    """Native optimizer must return score 1 before the held-out gate is reachable.
    Baseline current-run evidence is reused, not historic results. Every other mapping
    executes on fresh calibration cases. Candidate ranking is reported, not claimed to
    improve the exhaustive native search's wall time. No unseen cases reach optimizer.
    """
    loop=asyncio.get_running_loop();ordered=list(dict.fromkeys(['0000']+ranked+all_configs));results={'0000':baseline}
    target=OptimizationTarget(name=family,base_config={'mapping':'0000'},layers=['integration'],search_space={'mapping':ordered})
    candidates=[AgentCandidate(id='mapping-'+b,config={'mapping':b},target_name=family,layers=['integration'],patch={'mapping':b},metadata={'model_rank':ranked.index(b)+1 if b in ranked else None}) for b in ordered]
    def grade(c):
        bits=c.config['mapping']
        if bits not in results:results[bits]=asyncio.run_coroutine_threadsafe(execute(bits),loop).result(timeout=120)
        r=results[bits];score=r['passed']/r['total'] if r['total'] else 0
        return CandidateEvaluation(candidate=c,score=score,reason=f"{r['passed']}/{r['total']} exact independent outcomes",metadata={'grade_artifact':f"{r['stage']}-{bits}-grades.json"})
    emit('phase',{'message':'Future AGI native optimizer is evaluating and selecting the best bounded repair.'})
    result=await asyncio.to_thread(lambda:AgentOptimizer(target=target,candidates=candidates,evaluate_candidate=grade,auto_diagnose=False).optimize());artifact=result.model_dump(mode='json');write(Path(folder)/'future-agi-optimizer.json',artifact)
    winner=result.best_candidate.config['mapping'] if result.final_score==1.0 else None
    if winner is not None and results[winner]['passed']!=results[winner]['total']:raise RuntimeError('Native optimizer decision does not match independent checks')
    emit('optimizer',{'best_mapping':winner,'score':result.final_score,'total_evaluations':result.total_evaluations,'engine':artifact['metadata']['optimizer']})
    return winner
