"""Authored v1 consumer. It assumes old camelCase API attributes."""
def interpret(result,tool):
    error=getattr(result,'isError',False)
    details=getattr(result,'structuredContent',None) or {}
    schema=getattr(tool,'inputSchema',None)
    wire=tool.model_dump(mode='json')
    return {'reported':'REJECTED' if error else 'CONFIRMED','receipt':details.get('receipt'),
            'wire_schema':isinstance(wire.get('inputSchema'),dict), 'schema_lookup':isinstance(schema,dict)}
