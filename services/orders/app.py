from common import make_app
from pydantic import BaseModel,Field
from uuid import uuid4
app=make_app("orders"); ORDERS=[]
class Order(BaseModel):
    product_id:str
    quantity:int=Field(ge=1,le=20)
    payment_id:str
@app.post("/orders")
def create(o:Order):
    item={"order_id":"ORD-"+uuid4().hex[:8].upper(),**o.model_dump(),"status":"confirmed"}; ORDERS.append(item); return item
@app.get("/orders")
def list_orders(): return ORDERS[-100:]
