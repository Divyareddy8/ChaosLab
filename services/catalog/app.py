from common import make_app
from fastapi import HTTPException
app=make_app("catalog")
PRODUCTS={"SKU-1":{"product_id":"SKU-1","name":"ChaosLab Demo Keyboard","price":1499},"SKU-2":{"product_id":"SKU-2","name":"Demo Mouse","price":799}}
@app.get("/products")
def products(): return list(PRODUCTS.values())
@app.get("/products/{pid}")
def product(pid:str):
    if pid not in PRODUCTS: raise HTTPException(404,"Product not found")
    return PRODUCTS[pid]
