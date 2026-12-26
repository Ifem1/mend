"""Actual Future AGI FITracer spans exported locally; remote Observe is opt-in and not configured."""
import contextvars,functools,inspect,json
from contextlib import contextmanager
from pathlib import Path
from fi_instrumentation import FITracer,TraceConfig
from fi_instrumentation.fi_types import FiSpanKindValues
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import Status,StatusCode
current=contextvars.ContextVar('mend_tracer',default=None)
@contextmanager
def run_trace(folder,release):
    provider=TracerProvider(sampler=ALWAYS_ON,resource=Resource.create({'service.name':'mend','project_name':'mend-local','project_type':'OBSERVE'}))
    exporter=InMemorySpanExporter();provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer=FITracer(provider.get_tracer('mend'),config=TraceConfig(hide_inputs=True,hide_outputs=True,hide_error_details=True))
    token=current.set(tracer)
    try:
        with tracer.start_as_current_span('mend.verify',fi_span_kind=FiSpanKindValues.AGENT,attributes={'mend.release':release},record_exception=False,set_status_on_exception=False) as span:
            try:yield span
            except Exception:
                span.set_status(Status(StatusCode.ERROR));raise
    finally:
        current.reset(token)
        spans=[]
        for s in exporter.get_finished_spans():
            spans.append({'name':s.name,'trace_id':format(s.context.trace_id,'032x'),'span_id':format(s.context.span_id,'016x'),'parent_span_id':format(s.parent.span_id,'016x') if s.parent else None,'start_ns':s.start_time,'end_ns':s.end_time,'status':s.status.status_code.name,'attributes':{k:v for k,v in dict(s.attributes or {}).items() if k.startswith(('mend.','fi.span.','gen_ai.span.'))}})
        Path(folder,'future-agi-trace.json').write_text(json.dumps({'source':'fi-instrumentation-otel 1.5.2, local OpenTelemetry export; no cloud upload','spans':spans},indent=2))
        provider.shutdown()
@contextmanager
def span(name,kind,attrs=None):
    tracer=current.get()
    if tracer is None:yield None;return
    with tracer.start_as_current_span(name,fi_span_kind=kind,attributes=attrs or {},record_exception=False,set_status_on_exception=False) as s:
        try:yield s
        except Exception:
            s.set_status(Status(StatusCode.ERROR));raise
def traced(name,kind,attributes=lambda *a,**kw:{}):
    def decorator(fn):
        if inspect.iscoroutinefunction(fn):
            @functools.wraps(fn)
            async def wrapped(*a,**kw):
                with span(name,kind,attributes(*a,**kw)) as s:
                    result=await fn(*a,**kw)
                    if s is not None and isinstance(result,dict) and 'passed' in result:s.set_attribute('mend.passed',result['passed']);s.set_attribute('mend.total',result['total'])
                    return result
            return wrapped
        @functools.wraps(fn)
        def wrapped(*a,**kw):
            with span(name,kind,attributes(*a,**kw)):return fn(*a,**kw)
        return wrapped
    return decorator
