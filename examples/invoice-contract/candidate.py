"""Trusted local integration fixture. Real Pydantic v2 models, synthetic invoice records."""
import json,sqlite3,uuid
from typing import Optional,Union
from pydantic import create_model,Field,ValidationError
from pydantic.v1 import BaseModel as V1,Field as V1Field
class OldInvoice(V1):
    account:Union[int,str]=V1Field(alias='accountId')
    memo:Optional[str]
    amount:int
def run(mapping,data,db_path):
    trial=uuid.uuid4().hex
    with sqlite3.connect(db_path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS deliveries(trial TEXT PRIMARY KEY, wire TEXT)')
        try:
            if mapping=='v1':
                v=OldInvoice.parse_obj(data);wire=v.dict(by_alias=True)
            else:
                account=Field(alias='accountId',union_mode='left_to_right') if mapping[0]=='1' else Field(alias='accountId')
                cls=create_model('Invoice',account=(Union[int,str],account),memo=(Optional[str],None if mapping[1]=='1' else ...),amount=(int,...))
                v=cls.model_validate(data);wire=v.model_dump(by_alias=mapping[2]=='1')
            db.execute('INSERT INTO deliveries VALUES(?,?)',(trial,json.dumps(wire,sort_keys=True)))
            result={'status':'ACCEPTED','wire':wire}
        except (ValidationError,ValueError):
            result={'status':'REJECTED','wire':None}
    return {'trial':trial,'output':result}
def inspect(trial,db_path):
    with sqlite3.connect(db_path) as db:
        r=db.execute('SELECT wire FROM deliveries WHERE trial=?',(trial,)).fetchone()
    return {'status':'ACCEPTED','wire':json.loads(r[0])} if r else {'status':'REJECTED','wire':None}
