from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlmodel import select
from ..models import Library, LibraryItem
from ..schemas import LibraryCreate, LibraryItemCreate
from ..db import get_session
from ..auth import AuthContext, get_auth_context

router = APIRouter(prefix="/libraries", tags=["libraries"])

@router.get("/", response_model=List[Library])
def list_libraries(ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        return s.exec(select(Library).where(Library.workspace_id == ctx.workspace_id)).all()

@router.post("/", response_model=Library)
def create_library(lib: LibraryCreate, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        db = Library.from_orm(lib)
        db.workspace_id = ctx.workspace_id
        s.add(db)
        s.commit()
        s.refresh(db)
        return db

@router.get("/{lib_id}", response_model=Library)
def get_library(lib_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        lib = s.get(Library, lib_id)
        if not lib or lib.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Library not found")
        return lib

@router.put("/{lib_id}", response_model=Library)
def update_library(lib_id: int, lib_in: LibraryCreate, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        lib = s.get(Library, lib_id)
        if not lib or lib.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Library not found")
        lib.name = lib_in.name
        lib.description = lib_in.description
        s.add(lib)
        s.commit()
        s.refresh(lib)
        return lib

@router.delete("/{lib_id}")
def delete_library(lib_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        lib = s.get(Library, lib_id)
        if not lib or lib.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Library not found")
        s.delete(lib)
        s.commit()
        return {"ok": True}

# Items
@router.post("/{lib_id}/items", response_model=LibraryItem)
def add_item(lib_id: int, item: LibraryItemCreate, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        lib = s.get(Library, lib_id)
        if not lib or lib.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Library not found")
        db_item = LibraryItem(library_id=lib_id, **item.dict())
        db_item.workspace_id = ctx.workspace_id
        s.add(db_item)
        s.commit()
        s.refresh(db_item)
        return db_item

@router.get("/{lib_id}/items", response_model=List[LibraryItem])
def list_items(lib_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        return s.exec(
            select(LibraryItem).where(
                LibraryItem.library_id == lib_id,
                LibraryItem.workspace_id == ctx.workspace_id,
            )
        ).all()

@router.put("/items/{item_id}", response_model=LibraryItem)
def update_item(item_id: int, item: LibraryItemCreate, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        db_item = s.get(LibraryItem, item_id)
        if not db_item or db_item.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Item not found")
        db_item.text = item.text
        db_item.weight = item.weight
        db_item.tags = item.tags
        s.add(db_item)
        s.commit()
        s.refresh(db_item)
        return db_item

@router.delete("/items/{item_id}")
def delete_item(item_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        db_item = s.get(LibraryItem, item_id)
        if not db_item or db_item.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Item not found")
        s.delete(db_item)
        s.commit()
        return {"ok": True}
