from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlmodel import select
from ..models import Template, TemplateVersion
from ..schemas import TemplateCreate
from ..db import get_session
from ..auth import AuthContext, get_auth_context

router = APIRouter(prefix="/templates", tags=["templates"])

@router.get("/", response_model=List[Template])
def list_templates(ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        return s.exec(select(Template).where(Template.workspace_id == ctx.workspace_id)).all()

@router.post("/", response_model=Template)
def create_template(t: TemplateCreate, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        dbt = Template.from_orm(t)
        dbt.workspace_id = ctx.workspace_id
        dbt.current_version = 1
        s.add(dbt)
        s.commit()
        s.refresh(dbt)
        s.add(
            TemplateVersion(
                template_id=dbt.id,
                workspace_id=ctx.workspace_id,
                version=1,
                body=dbt.body,
                note="Initial version",
            )
        )
        s.commit()
        return dbt

@router.get("/{template_id}", response_model=Template)
def get_template(template_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        t = s.get(Template, template_id)
        if not t or t.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Template not found")
        return t

@router.put("/{template_id}", response_model=Template)
def update_template(template_id: int, t_in: TemplateCreate, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        t = s.get(Template, template_id)
        if not t or t.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Template not found")
        t.name = t_in.name
        t.body = t_in.body
        t.current_version = (t.current_version or 1) + 1
        s.add(t)
        s.commit()
        s.refresh(t)
        s.add(
            TemplateVersion(
                template_id=t.id,
                workspace_id=ctx.workspace_id,
                version=t.current_version,
                body=t.body,
                note="Updated from editor",
            )
        )
        s.commit()
        return t

@router.delete("/{template_id}")
def delete_template(template_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        t = s.get(Template, template_id)
        if not t or t.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Template not found")
        s.delete(t)
        s.commit()
        return {"ok": True}


@router.get("/{template_id}/versions", response_model=List[TemplateVersion])
def list_template_versions(template_id: int, ctx: AuthContext = Depends(get_auth_context)):
    with get_session() as s:
        t = s.get(Template, template_id)
        if not t or t.workspace_id != ctx.workspace_id:
            raise HTTPException(status_code=404, detail="Template not found")
        return s.exec(
            select(TemplateVersion).where(
                TemplateVersion.template_id == template_id,
                TemplateVersion.workspace_id == ctx.workspace_id,
            )
        ).all()
