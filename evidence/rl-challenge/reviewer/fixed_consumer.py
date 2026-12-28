"""Authored v1 consumer. It assumes old camelCase API attributes."""
def interpret(result,tool):
    error=getattr(result,'is_error',False)
    details=getattr(result,'structured_content',None) or {}
    schema=getattr(tool,'input_schema',None)
    wire=tool.model_dump(mode='json',by_alias=True)
    return {'reported':'REJECTED' if error else 'CONFIRMED','receipt':details.get('receipt'),
            'wire_schema':isinstance(wire.get('inputSchema'),dict), 'schema_lookup':isinstance(schema,dict)}
