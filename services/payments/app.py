from common import make_app
from pydantic import BaseModel,Field
from uuid import uuid4
app=make_app("payments")
class Charge(BaseModel): amount:float=Field(gt=0,le=100000)
@app.post("/charge")
def charge(c:Charge): return {"payment_id":"PAY-"+uuid4().hex[:8].upper(),"amount":c.amount,"status":"captured"}
