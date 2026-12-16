"""Shared FastAPI entry point with authenticated CRM and BI routes."""
from fastapi import Depends, FastAPI

from app.analytics.routes import build_router, catalog, postgres_db
from app.auth.routes import require_manager, router as auth_router
from app.inventory.routes import router as inventory_router

from .routes import router as crm_router

app = FastAPI(title="Hobby Games")
app.include_router(auth_router)
app.include_router(crm_router)
app.include_router(inventory_router)
app.include_router(build_router(postgres_db, require_manager))


@app.get("/api/products")
def products(db=Depends(postgres_db)):
    return catalog(db)
